# Hierarchical CPU turns and measured ceilings

The [execution-budget contract](../../../../wiki/spec/resources/execution_budgets.md)
charges CPU time to the running program under its enclosing caps. Serving another
program neither transfers its budget nor grants scheduling priority. Provider request
throttling stays in userspace, and caller-funded execution is deferred. The scheduling
and accounting choices below are lab policy.

That contract also requires owner-controlled suspend/resume of any owned subtree with
independent suspension gates and preserved accounting—separate from tasks blocking or
sleeping. The budget gates here are reusable building blocks, not an implementation of
suspend/resume or session lock; see
[remaining lifecycle work](../../../../TASKS_RUST.md#next-work-in-recommended-order).

[Scheduler entrance](scheduler.rs) manages task states (wake sleepers, park the current
task, pick a turn, mark it running). [shares entrance](shares/shares.rs) rotates turns
across the ownership tree without knowing about contexts, IPC, or matrices.
[budget entrance](budget/budget.rs) tracks measured CPU time and blocks exhausted
accounts before turn selection. Both share the same ownership tree.

Initial processes are root accounts, with each launch account nested under its current
owner. At every level, the owner's runnable task and each runnable direct-child subtree
take turns in rotation, descending recursively into the chosen subtree. A parent with
two runnable children splits its outer turn three ways rather than adding three external
competitors. Blocked, sleeping, vacant, and exhausted branches do not compete, so unused
turns go to eligible branches. CPU budgets refill over time up to their burst cap;
unused turns earn no extra credit.

For example, two continuously runnable root accounts alternate turns. If one has a
parent plus two children, those three share its half while the other root still gets
every second turn. Deeper descendants subdivide only their own inner turn. Owners
control subdivision within their envelope; weights and per-child minimums are not
implemented yet.

## Admission and lifetime

[Session preparation](../user_tasks/startup/startup.rs) installs the boot ownership tree
before admission. [Launch-loan commit](../user_tasks/lifecycle/delegation.rs) reparents
dormant accounts only after all fallible steps succeed.
[Reclamation](../user_tasks/lifecycle/lifecycle.rs) returns their scheduling parent with
launch rights once descendants are physically freed. IPC storage charges stay on their
original launch account independently.

The launch graph requires parents to precede children. Intrusive lists track active
direct-child branches, so a local budget gate hides an entire subtree without walking
descendants. State updates walk up only while ancestor activity changes, and selection
visits only active siblings in cyclic slot order—skipping vacant, blocked, and sleeping
slots—though cost still scales with active sibling count and depth. All lists and
[indexed deadline heaps](deadlines.rs) preallocate at construction. Cancelling a sleep
removes its deadline before slot reuse. Sleep ticks extend the wrapping clock
internally, so consecutive samples and sleep lengths must stay under half the clock
range. Rotation cursors survive exit, slot reuse, and loan transfers, so restarting
cannot reset an ancestor's rotation. Kernel tasks use a flat round-robin tree. CPU usage,
credit, and debt also survive replacement and loan transfers: past charges stay on past
ancestors, and future work charges the current chain. This adds no user-visible task ID,
tree query, or scheduling syscall.

## Measured execution and configuration

A profile's `cpu_budget_us` (0-100,000) sets a **burst allowance** in microseconds and a
**continuous refill rate** of `allowance / 100,000` of one CPU. Zero or omitted adds no
local cap while keeping ancestor caps. Empty `Config.cpu_limits` behaves the same. Host
composition, boot build, and kernel admission validate these values.

For example, `cpu_budget_us: 20000` starts with 20 ms of credit and refills at 20% of
one CPU, letting it run about 25 ms initially because credit refills while running. This
is a token bucket, not a fixed 20 ms slice per 100 ms window: over time T from full
credit, allowance is `20 ms + 0.2T` plus any overrun before the next check. Overruns
become debt that delays future runs and never clear on timer ticks, restarts, or loan
transfers. Idle refill caps at 20 ms.

Caps are ceilings, not reservations: their sum may exceed one CPU, and turn rotation
arbitrates contention. A child cap larger than its parent's never widens the parent.
`Launch::assign_cpu` updates an idle child's rate while keeping debt and clamping credit
without refilling it. Active-child updates and virtual core counts are not implemented.

[The architecture clock](../../arch/isa/x86_64/cpu_clock.rs) reads an ordered TSC
calibrated once against five 100-Hz PIT ticks, assuming a fixed-rate single-CPU QEMU
host. Microsecond samples capture partial quanta, short syscalls, and yields, measuring
elapsed path time rather than retired instructions or host CPU (host stalls affect
readings). Clock qualification, frequency scaling, migration, and multicore sync are not
implemented. Ordering follows the
[Intel RDTSC instruction reference](https://cdrdv2-public.intel.com/789581/325383-sdm-vol-2abcd.pdf).

[User traps](../user_tasks/execution/traps.rs) charge the outgoing task up to the
scheduling point, including syscall and IRQ work while selected; restore overhead after
that charges the incoming task. On the boot stack, spawn attempts (even failed ones)
charge the requester, page calls charge the caller, and physical cleanup charges the
exiting account before loan return. Boot admission, idle housekeeping, and pre-user work
have no app sponsor.

Each interval charges the task and every current ancestor once. Internal `CpuReport`
totals split direct from subtree time and survive replacement (returned only to boot
tests). `CPU_READ` exposes only the caller's direct microseconds via its clock grant and
checked copyout, subtracting a private baseline on dynamic slot reuse and revealing no
other account or machine total. Work done in a separate provider for a blocked caller
still charges the provider's tree.

Accounting updates only the charged chain and accounts with due repayment deadlines,
rather than scanning all accounts. Idle refill settles before charging or changing rates;
running refill and charge compute together, keeping fractional credit and burst caps.
Exhausted accounts get one indexed repayment deadline each and stay ineligible at zero
credit; cancellation and restart keep debt. Boot setup and `vacancy()` may scan the
arena, while ready/finished checks use maintained state. The
[wait coordinator](../user_tasks/execution/waits/README.md) targets IPC, device, and
child waiters, and [deferred work](../user_tasks/execution/deferred/README.md) uses
pending sets and yielding boot-stack steps; admission and reclamation still need finer
work bounds.

## What a turn means

The x86-64 lab preempts on the next periodic timer tick; blocking, yielding, exit, and
deferred boot work can end a turn sooner. Nonblocking syscalls and device IRQs keep the
current task's turn.

Equal turns do not mean equal CPU time. Measured ceilings cap long-term usage before
returning to user mode, but a spinning task can overrun until the next ~10 ms tick (plus
any IRQ-masked kernel work), and already-accepted deferred work finishes and charges even
into debt. Without exhaustion-timed preemption or proven kernel latency bounds, this is
not a hard instantaneous cap or deadline guarantee.

When every ready task is throttled, the boot loop halts until an interrupt so timer
refill restores eligibility without external wakes. Priorities, weighted fairness,
reservations, call-budget donation, SMP, and timing isolation remain future work. The
next step is a qualified clock, exhaustion preemption, bounded kernel work, and explicit
grants for privileged service scheduling.

## Evidence

[Host tests](shares/tests.rs) verify exact nested turns, sibling turns, idle reuse,
wakeup without saved credit, nonblocking calls, restart persistence, loan reparenting,
and dormant admission. [Task-state tests](tests.rs) cover cancellation, stale IDs,
sleeping, and clock wrap.

The [QEMU composition](../../boot/uefi/lab/supervision/cpu/cpu.rs) runs the
[userspace fixture](../../../../source/distribution/lab/supervision/process/cpu.omg) twice: one busy child,
then three via a nested launch loan, against an outside spinner reading the clock for 128
ticks. The outside task keeps about half the preemptions while the inner account splits
its turns, checking progress, loan return, cancellation, and full cleanup. Because
startup/teardown cross ticks, host tests verify exact counts and QEMU checks tolerance.
Workers park on IPC until the whole subtree starts so early children do not skew lifetime
counts during batched admission.

[Budget host tests](budget/tests.rs) verify fractional charging, ancestor caps, debt,
restart persistence, idle refill, yield pressure, and loan moves.
[The measured QEMU fixture](../../boot/uefi/lab/supervision/cpu/budget.rs) adds capped
single/nested spinners, yield loops, repeated child replacement with a child cap, and
all-tasks-throttled recovery, verifying totals, outside progress, and cleanup (its 30 ms
overrun margin is a test threshold, not a kernel bound).

Run `cargo test --locked` in `source-rs/`, then from the repo root:

```powershell
python tools/boot-harness-rs/run.py --smoke --release --timeout 120
```

Randomized tests compare maintained selection against slot scans over 20,000 state, gate,
and reparenting steps, and lazy accounting against eager arithmetic over 10,000 sample,
rate, and tree changes. Operation-count checks run three active accounts inside 50,000
reserved slots and verify 10,000 future sleepers need one heap-root check per idle
dispatch (host checks only, not a claim that the kernel runs 50,000 tasks).

Smoke also runs a [periodic userspace probe](../../../../source/distribution/lab/supervision/process/timing.omg)
beside a busy peer, a yielding peer, an insufficient CPU cap, and 1-page/max-size memory
churn, buffering 16 samples before logging and verifying progress, throttling, and
cleanup. Smoke builds also buffer kernel-phase timings until session exit; see the
[timing preparation and kernel-work audit](timing.md) for limits and next steps.

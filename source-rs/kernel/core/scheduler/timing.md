# Timing preparation and remaining kernel work

This is the Rust kernel's timing audit, not a real-time guarantee. Start with
[scheduler policy](README.md); execution runs through
[user traps](../user_tasks/execution/traps.rs) and the
[boot-stack loop](../user_tasks/execution/execution.rs). The same scheduler also serves
the trusted-kernel-task lab. Kernel privilege gives no scheduling priority, and kernel
and user tasks do not yet share one concurrent scheduler.

## What is prepared

- Preallocated scheduler state, maintained runnable branches, indexed sleeper deadlines,
  and lazy CPU accounting avoid scanning dormant accounts, though wide active sibling
  sets, deep trees, and simultaneous deadlines still take proportional work.
- Persistent hierarchical CPU caps: reparenting and restarts never clear debt, and
  ancestor caps gate every descendant.
- Separate admission, authority, physical funding, and executable ownership provide clean
  boundaries for future analysis, not timing guarantees.
- A repeatable periodic workload runs in x86 smoke. The desktop uses the exact same
  scheduler with no special priority or extra ABI.
- [Targeted wait completion](../user_tasks/execution/waits/README.md) replaces broad
  waiter scans with IPC receiver hints, child-outcome subscriptions, device routes, and
  indexed deadlines (completion owners still check permissions). Retry bursts run in
  waves of at most eight candidates per call, continued by the boot loop; subtree
  cancellation withdraws all descendant authority before running one completion batch for
  survivors.
- [Deferred work](../user_tasks/execution/deferred/README.md) tracks pending items in
  bitmaps and yields between coherent boot steps: private allocation zeroes up to eight
  pages per step while holding unpublished state and funding. Executable loading batches
  up to eight image/stack pages and 8 KiB of file bytes per turn behind a format decoder,
  publishing the child only when done (pages exceeding the byte cap wait for the next
  turn; BSS/stack spend only the page cap). Before loading, x86 copies up to 64
  supervisor leaves per step while ARM64 borrows its permanent supervisor branch; device
  framebuffers also map up to 64 leaves per step before publishing contexts or device
  rights.
- Subtree cleanup advances one task or draft per step, freeing up to eight private
  frames. Dead-task alias cleanup scans up to 32 entries and unmaps at most one object,
  freeing up to eight backing frames per visit. Explicit release, allocation cancel,
  executable references, and discarded IPC attachments share that eight-frame budget
  while keeping slots, outcomes, and loans until collection.

## Non-preemptible work inventory

The current userspace session is single-CPU. Traps and deferred boot steps run with IRQs
masked, separated by explicit interrupt and yield windows, so raising arena or object
caps can still raise interrupt latency. The table lists structural bounds, not qualified
time bounds.

IPC grant layout bounds per-task close to 192 packed boot records plus the task's 48
dynamic slots (240 candidates at 31 tasks instead of scanning all 1,680 records).
Incoming transfers live in the recipient's dynamic range (asserted on install). Cascading
escrow discard still visits affected hidden rights, and sponsorship, launch/link, and
subtree sweeps remain atomic, adding no extra index to maintain. Boot endpoint
replacement clears its three grant records; pair acceptance checks six records to find
the peer's boot index. Handle-budget queries check only the caller's dynamic range
including escrow. [Capacity policy tests](../ipc/tests/withdrawal.rs) fill all 192
dynamic channels, 64 boot endpoints, and 48 visible/hidden grants while preserving
unrelated queues, channel charges, discard notifications, and fresh restart names.

Every reclamation step checks physical and funding conservation, reusing one page-object
backing scan across both equations instead of scanning twice. Tasks, drafts, and backing
are still recounted independently against the allocator and funding ledgers each step, so
that atomic recount still scales with active backing.

| Path | Work while IRQs are masked | Next boundary needed |
| --- | --- | --- |
| [Trap dispatch](../user_tasks/execution/traps.rs) | Poll installed device owners and keyboard; gather due waiters and retry up to eight candidates per wake invocation; inspect fixed deferred-work flags/sets | Measure whole-trap work, due-timer extraction, direct wakes and grant lookup; standalone close and boot/collection retain independent completion calls |
| [Copied IPC delivery](../user_tasks/syscalls/ipc/delivery.rs), [readiness](../user_tasks/syscalls/ipc/readiness.rs) | Bounded message copy and capability/handle validation for each candidate in a finite retry wave; overflow continues on the boot stack | Bound grant lookup and aggregate closure work; preserve messages on failed copyout and wake on revocation/death |
| [Spawn](../user_tasks/lifecycle/spawn.rs), [construction](../user_tasks/admission/construction.rs) | One rotating admission per step; at most 64 supervisor/device leaves or eight image/stack pages; a refused draft returns up to eight frames per visit before waking its caller; decoding, bare-root allocation/rollback, runtime tables and final grant commit remain whole phases | Measure and bound remaining phases; retain private root/source custody and revalidate authority before publication |
| [Runtime memory](../user_tasks/memory/memory.rs), [allocation](../user_tasks/memory/allocation.rs) | Advance one rotating caller per step; allocation zeros up to eight pages; release/cancellation return up to eight frames; final map and seal/unmap remain whole-region operations; separate reference and escrow paths each retire up to eight frames | Measure and bound remaining mapping phases. Publication cannot expose a partly initialized or writable sealed object |
| [Reclamation](../user_tasks/lifecycle/reclamation.rs), [alias cleanup](../user_tasks/memory/closing.rs) | Withdraw all canceled authority; one rotating task/draft cleanup step with up to 32 metadata entries, one object's atomic unmap or eight private/backing frames; final collection and conservation assertions remain whole operations | Bound single-object unmap and metadata bursts; retain retiring slots and funding until their physical cleanup completes |
| [Kernel heap](../memory/heap.rs) | Interrupt masking covers the allocator lock; allocation/free cost depends on free-list state | Keep timing-critical paths allocation-free; preallocate their working sets rather than assume a lock makes allocation time predictable |
| [Diagnostic sink](../../boot/uefi/diagnostics.rs) and privileged device adapters | Bounded user writes can still poll hardware under IRQ masking; close/reset also invokes device operations | Audit polling bounds per device and decouple ordinary diagnostics; buffer timing samples outside the measured workload |

The arena holds at most `MAX_TASKS` (31) tasks, with separate caps for regions, readers,
mappings, and frames in [user](../../contracts/user.rs) and
[memory](../../contracts/memory.rs). Do not extrapolate the host scheduler's 50,000-slot
test to these runtime tables. Startup, vacancy lookup, and final session collection may
scan the arena while outside time-critical intervals.

**Do not simply enable interrupts inside the existing boot-loop borrow.** Traps access
the pinned session through `ACTIVE`, so interrupting an exclusive Rust borrow causes UB,
and half-staged authority or mappings are unsafe to re-enter. Deferred steps solve this
by dropping all borrows and publishing coherent session state before opening the IRQ
window; an explicit boot yield can run a peer with work pending (whose next trap returns
to boot), while an idle IRQ never bypasses queued cleanup.

## Periodic observations

See [guest workload](../../../../source/distribution/lab/supervision/process/timing.omg) and
[kernel assertions](../../boot/uefi/lab/supervision/cpu/timing.rs), run via the release
smoke command in the scheduler guide.

Each of 16 jobs waits for a release eight 100-Hz ticks apart, then burns at least
1,000 microseconds of accounted CPU. Three runs use a busy peer, a yielding peer, and a
busy peer with the periodic account capped at 1,000 us per 100,000 us (too low to sustain
1 ms every 80 ms—an intentional overload test, not a reservation test).

`CPU_TIMING` logs scheduled release, first user tick after wake, completion tick, and
charged CPU microseconds. `start - release` shows wake lateness and `finish - release`
shows response time, both including clock-syscall overhead on a coarse timer rather than
exact IRQ timestamps. Charged CPU includes kernel work and logging after collection, and
host scheduling skews QEMU's clock.

Assertions verify timeout wakes, completed jobs, peer progress, throttling in the capped
case, and full cleanup—not a hard deadline bound. Separate budget tests cover restart
debt, hierarchical overload, and all-throttled idle recovery.

## Buffered kernel-phase observations

Under smoke's `memory-lab` feature,
[execution timing](../user_tasks/execution/timing/timing.rs) preallocates counters to
record count, total microseconds, max, and >=1 ms counts for selected Rust bodies without
allocating or printing mid-run, dumping `KERNEL_PHASE` only after session exit. Ordinary
builds drop the counters and clock reads with no ABI change.

Outer trap and deferred-step spans include their nested phases: admission splits decode,
bare root, supervisor batches, image batches, runtime tables, and framebuffer; cleanup
splits withdraw, retire, collect, and conservation; memory splits operation types plus
executable/escrow cleanup. `Close` covers standalone task withdrawal and waiter retry.
`Withdraw` now counts only visits with queued cancellations (including the full
descendant sweep and single completion batch), so averages are not comparable to older
runs that counted empty visits. The
[subtree fixture](../user_tasks/lifecycle/withdrawal_test.rs) fills all 31 task slots (1
owner, 1 survivor, 29 descendants across two lent branches respecting per-spawn loan
caps), verifying queued grandchildren, one completion batch, surviving delivery, and
cleanup (older runs used only 9 descendants). `WaitCompletion` measures hint/timer
gathering and one retry wave including empty calls;
[burst fixture](../user_tasks/execution/waits/burst.rs) drains 24 simultaneous waiters in
three visits with no extra IRQ. These spans are inclusive (never sum them), omit assembly
entry/exit and boot-loop switches, and exclude initial boot admission while user
diagnostic writes still show up in syscall spans.

Image loading adds lab-only per-page spans inside `ImageBatch`: `ImageBacking`
(allocation and ledger growth), `ImageFile` (copy prefix + zero tail), `ImageZero`
(zero BSS/stack page), and `ImagePublish` (cache maintenance, table allocation, leaf
install—not task publication). Backing refusals count before returning so they can exceed
initialized pages, and mapping refusals count in `ImagePublish`. These stats are per
attempted page while `ImageBatch` is per turn (do not sum them). Initial boot admission
and ordinary builds omit them.

The loader copies each file prefix directly and zeroes only the tail rather than zeroing
whole pages twice, initializing every byte before cache flush or mapping. Host tests
check all 4,097 prefix lengths with poisoned buffers and sentinels for contiguous and
frame-backed sources; cursor tests check partial pages, BSS, gaps, and stack. Booted runs
assert <=8 KiB of file bytes per turn and exact per-page counts on both ISAs.

The 8 KiB file cap reflects file-copy dominance in x86 QEMU; it is a structural bound,
not a qualified time bound. Single-page copies stay atomic and host jitter affects all
timings.

[Registered-wait observations](../user_tasks/execution/timing/README.md) separately log
completion-to-selection microseconds (including CPU-cap waits) and deadline lateness in
ticks, clearing stale timestamps on cancel and skipping immediate/non-wait paths.
`--verify-waits` matches periodic samples to blocked waits (fewer than 16 if later
deadlines already expired).

`DecodeRoot` wraps the first step's `Decode` and `Root`. `Root` now ends after bare-root
allocation (plus ARM64's constant supervisor borrow), moving x86 leaf copies into
`KernelMappings`—do not mistake the shorter `Root` span for eliminated work.

The periodic fixture also runs alongside 1-page and 128-page allocate, freeze, unmap,
remap, and release churn, with peers leaving two mapped and two unmapped objects at exit
to test retirement (the ledger fits two max-size objects beside the image). Assertions
check correctness, progress, and cleanup, with no elapsed-time threshold.

```powershell
python tools/boot-harness-rs/run.py --smoke --release --timeout 180
omega run --psi-work-budget 100000000 tools/boot-harness-rs/timing-report/build.omg -- build/boot-harness-rs/smoke/serial.log
```

The report separates the five periodic runs; `--all` adds other sessions (keep the full
serial log for fixture labels). Host scheduling, QEMU translation, and probes affect
numbers, so compare repeated runs and structural work rather than single maxima—these
samples prove neither desktop speedups nor WCET bounds.

`RegionTables` and `Framebuffer` now count only admissions that request those mappings
(avoiding zero-work dilution), and `Framebuffer` logs one sample per batch. The
real-frame admission fixture logs a clean build before its failure sweep, and the
reference-retirement fixture drains 70 objects (65 single-page, 5 max-size) with two
kernel refs each beside one live owner mapping.

Seal and unmap now scan the mapping ledger once per region, and ISA backends walk each
leaf table once (1-2 walks for a 128-page object instead of 128), compacting the ledger
atomically on unmap. Map installation validates the full range before writing through
pre-reserved tables (2-4 walks, no allocation or parent edits; x86 admission pre-sets
parent flags), leaving everything unchanged on failure and updating the ledger only on
success. Real-frame tests verify every removed page, retained alias, and slot alignment
on both ISAs; x86 tests check permissions and physical addresses across all three parent
levels, snapshot tables on refusal, and sweep every leaf collision with clean retry.

ARM64 runtime-table reservation now steps by 2-MiB leaf-table spans like x86 (14 walks
instead of 6,708), staying atomic without changing table ownership. Physical tests verify
allocation-free mapping in every slot, repeat reservation, and full rollback.

## Next preparation steps

1. Bound remaining event and retirement bursts while preserving terminal and deadline
   order. Waiter retries use eight-candidate waves and subtree withdrawal coalesces them,
   leaving the authority sweep, due-timer extraction, and direct device wakes atomic. Use
   registered-wait completion-to-selection timings before changing dispatch policy.
2. Measure remaining uninterrupted allocation, admission, and cleanup work under load.
   Backing refunds, allocation rollback, and reference cleanup batch; object map/seal/
   unmap walk tables in bulk but stay atomic. Add yield points where measurements justify
   them while keeping requester charging, private staging, and refusal tests.
3. Define guaranteed service separately from ceilings: budget, replenishment window,
   deadline, and overrun rules. Children cannot promise finer service than parents, and
   admission must account for IRQs, blocking, and kernel overhead rather than summing CPU
   shares.
4. Admit one restricted workload with resident preallocated memory and bounded
   dependencies while desktop apps stay best-effort.

For the Omega port, keep three inputs distinct: authored requests, trusted evidence about
them, and granted resources. WCSU proves space, not native execution time; evidence must
state executable, target, assumptions, and cost model, and Rust-lab assumptions must stay
labeled. This milestone adds no compiler-certificate ABI, real-time admission syscall,
priority class, or certification claim.

ARM64 exception entry saves straight onto its permanent interrupt stack, and fatal kernel
faults switch to a separate terminal stack even if the IRQ stack overflowed;
[entry probes](../../arch/isa/aarch64/README.md#stack-safe-entry-and-terminal-faults)
check fault metadata and low-headroom returns. These assembly paths sit outside buffered
Rust phase samples and neither prove timing bounds nor recover from stack corruption.

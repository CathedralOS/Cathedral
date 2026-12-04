# Supervision proof

Start at [main.rs](main.rs) for role selection. The x86 smoke boot builds these roles in
[the supervision lab](../../../kernel/boot/uefi/lab/supervision/supervision.rs). Boot
supplies initial grants and verifies task outcomes and exact heap and frame cleanup;
userspace decides when to launch, communicate, cancel, and collect children.

The [restart entrance](restarts/restarts.rs) sends a shared command, waits for the child
fault, then collects the pending client reply. Its [client](restarts/client.rs) connects
to 32 service instances in turn, checks four echoes, triggers a deliberate fault, and
observes peer closure. Each failed connection must return private-page, reader-page,
channel, and notification usage to baseline before replying. Stolen launch/child names
and stale endpoint names are tested for refusal. The [service](restarts/service.rs)
always starts with fresh state.

[One-shot gates](gates.rs) coordinate completion in [failure probes](failures.rs) and
watchdog completion/idle probes, plus ready/start/done in [CPU tests](cpu.rs). They
signal before sending a wait-only right through typed endpoint transfer, needing no
copied payload, shared page, or clock. The transferred right stays funded even if the
sender exits immediately; the receiver consumes and releases it. This is a test gate, not
a general message protocol or proof that a wake means app work finished.

[Sibling tests](multiple.rs) keep one shared connection per child. A sibling's pending
reply stays intact while its neighbor is cancelled, reaped, and replaced, then finishes
without replay. Failed startup must leave the healthy connection working. Keyboard
readiness uses a gate so the raw input waiter keeps its clock-denied, clock-granted, and
exact timeout checks.

The [link graph](links/links.rs) keeps four owner connections; the app opens three shared
provider connections, and each provider serves separate owner and app streams. Sixteen
replacements alternate the app and its providers. [Name probes](links/names.rs) check
that unrelated clock and link names stay stable and previous instances fail. The first
non-probe command acts as the all-providers-live barrier, because starting the app does
not guarantee its providers have started yet.

These owners intentionally leave their final clients open until process exit instead of
dropping them in Rust. Closing them early would disconnect providers before the
parent-death cancellation test runs. Replacement clients close explicitly after child
collection and before reconnecting. Boot funds exact stream counts and checks that every
surviving child is cancelled and all heap and frames are reclaimed.

The [watchdog supervisor](watchdog/supervisor.rs) keeps a closure request open with its
client while waiting on the hung child. The [client and service](watchdog/watchdog.rs)
open shared control, echo the instance ID, and prepare; the service then consumes a hang
request without replying. Four instances block and four spin with no syscalls. An
independent observer reports start and progress before the supervisor cancels the child.
The waiting client must see peer closure and finish that owner request. The 12-tick
deadlines, idempotent cancel, stale tickets, and blocked/runnable cancellation counts
stay checked. Transport maintenance can add extra timeouts, so all sixteen expected
child-wait timeouts are still checked directly.

Shared runtime setup currently requires clocks, so absent-clock checks live in separate
[clockless probes](watchdog/probes.rs) started with no clock grant. They verify that
clock/CPU reads, timed task waits, timer-only and notification readiness waits, and timed
notification waits fail, while an untimed wait still consumes the original signal
afterward. This keeps absent-clock coverage without claiming the shared runtime works
without clocks.

The failed-admission self-loop checks that proposed endpoints stay usable after rejection,
so it still uses raw copied sends and receives. Raw stale-name probes in migrated tests
are likewise intentional permission checks. All app traffic in this fixture now uses
shared connections or payload-free notification gates; typed grant installation stays in
the kernel.

Run both release and debug `run.py --smoke` from `tools/boot-harness-rs/`. Debug runs
also test larger images and longer load paths. These fixtures are x86-only and do not
change F5 desktop builds.

# Supervision proof

Start at [process/main.omg](process/main.omg) for the individual supervision
roles built through [native/main.omg](native/main.omg). Boot supplies grants.
Userspace decides when to launch, communicate, cancel and collect children.

## One boot for several scenarios

The [upstream profile](../../../../tools/boot-harness-rs/profiles/omega-matrix-upstream.json)
boots [a separate supervisor](matrix/build.omg). Its [Matrix suite](process/scenarios/matrix.omg)
selects the launch and loans for each case, sends the selector as the second
startup word and checks the fixture's completion value. The supervisor and
the tested programs share only the installed process and service protocols.
Each case gets its own address spaces, grants and connections.

The compact case launches the upstream fixture with a shifted clock and
redirects diagnostic writes to its supervisor. The fixture reads both time
units, waits two local ticks and writes `VK` using the ordinary diagnostic
call. The supervisor receives those two bytes through the transferred IPC
endpoint. Errors 6016, 6017 and 6018 distinguish channel creation, launch
and delivery. The following launch reuses the grant with the ordinary
clock. [Virtual launch contract](../../../../wiki/spec/execution/components_and_matrices.md#virtual-clock-at-launch)

The [app suite](process/scenarios/apps.omg) reuses the same runner for
[installed Colors, Notes and Background](../omega-harnesses/README.md). Each fixture
borrows just its own app launch. The supervisor can start the next fixture
only after it collects the previous one and recovers its budget.

The [runner](process/scenarios/runner.omg) starts one fixture under ordinary
owner control. It lends up to fourteen launch handles. The supervisor
tries to spawn with each old handle while it is lent and again after
collection. Both attempts must return `BAD_HANDLE`. A busy child could
also refuse a spawn, so a different error fails the case. Code 6007
identifies the first check and 6015 the check after collection. The next
Matrix case obtains fresh handles before lending the same launches again.

A timeout requires cancellation and collection. The runner closes both
control ends and checks resource and notification counters before reporting
the result. The deadline covers the wait for the scenario.

A fixture can request a separate readiness check by setting
`ready_word` and `ready_ticks`. A
nonzero word requires exactly eight matching bytes on the owner reply
channel before the execution deadline starts. A failed check never counts
as an execution timeout. The outer harness timeout still bounds boot,
admission and kernel reclamation.

To add a case, choose its launch, loans, argument and wait interval in the
suite and check a distinct outcome before advancing. Keep service behavior
in the fixture. A fresh guest is still necessary when the test changes
firmware, initial grants or kernel startup.

## Individual supervision roles

The [restart entrance](process/restarts/main.omg) sends a shared command, waits for the
child fault, then collects the pending client reply. Its [client](process/restarts/client.omg)
connects to 32 service instances in turn, checks four echoes, triggers a deliberate fault,
and observes peer closure. Each failed connection must return private-page, reader-page,
channel, and notification usage to baseline before replying. Stolen launch/child names
and stale endpoint names are tested for refusal. The [service](process/restarts/service.omg)
always starts with fresh state.

[One-shot gates](process/gates.omg) coordinate completion in [failure probes](process/failures.omg)
and watchdog completion/idle probes, plus ready/start/done in [CPU tests](process/cpu.omg).
They signal before sending a wait-only right through typed endpoint transfer, needing no
copied payload, shared page, or clock. The transferred right stays funded even if the
sender exits immediately; the receiver consumes and releases it. This is a test gate, not
a general message protocol or proof that a wake means app work finished.

[Sibling tests](process/multiple.omg) keep one shared connection per child. A sibling's
pending reply stays intact while its neighbor is cancelled, reaped, and replaced, then
finishes without replay. Failed startup must leave the healthy connection working. Keyboard
readiness uses a gate so the raw input waiter keeps its clock-denied, clock-granted, and
exact timeout checks.

The [link graph](process/links/main.omg) keeps four owner connections; the app opens three
shared provider connections, and each provider serves separate owner and app streams.
Sixteen replacements alternate the app and its providers. [Name probes](process/links/names.omg)
check that unrelated clock and link names stay stable and previous instances fail. The
first non-probe command acts as the all-providers-live barrier, because starting the app
does not guarantee its providers have started yet.

These owners intentionally leave their final clients open until process exit instead of
closing them early. Closing them early would disconnect providers before the parent-death
cancellation test runs. Replacement clients close explicitly after child collection and
before reconnecting. Boot funds exact stream counts and checks that every surviving child
is cancelled and all heap and frames are reclaimed.

The [watchdog supervisor](process/watchdog/supervisor.omg) keeps a closure request open
with its client while waiting on the hung child. The [client and service](process/watchdog/main.omg)
open shared control, echo the instance ID, and prepare; the service then consumes a hang
request without replying. Four instances block and four spin with no syscalls. An
independent observer reports start and progress before the supervisor cancels the child.
The waiting client must see peer closure and finish that owner request. The 12-tick
deadlines, idempotent cancel, stale tickets, and blocked/runnable cancellation counts
stay checked. Transport maintenance can add extra timeouts, so all sixteen expected
child-wait timeouts are still checked directly.

Shared runtime setup currently requires clocks, so absent-clock checks live in separate
[clockless probes](process/watchdog/probes.omg) started with no clock grant. They verify
that clock/CPU reads, timed task waits, timer-only and notification readiness waits, and
timed notification waits fail, while an untimed wait still consumes the original signal
afterward. This keeps absent-clock coverage without claiming the shared runtime works
without clocks.

The failed-admission self-loop checks that proposed endpoints stay usable after rejection,
so it still uses raw copied sends and receives. Raw stale-name probes in migrated tests
are likewise intentional permission checks. All app traffic in this fixture now uses
shared connections or payload-free notification gates; typed grant installation stays in
the kernel.

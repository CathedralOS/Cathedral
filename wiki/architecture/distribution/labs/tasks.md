# Task labs

[Distribution guide](../index.md) · [Specification](../../../spec/README.md)

For runnable commands use the [Omega test selector](../../../tools/boot/harness.md#choosing-a-test).

## Child fault reports

The [Matrix supervisor](../../../../source/distribution/matrix/process/children/lifecycle/retirement.omg)
keeps the usual child exit marker. A fault also produces one 64-byte
[diagnostic](../../../../source/platform/libraries/task-diagnostics/fault.omg)
after the supervisor receives the exit record. The former separate address
and instruction lines used child kinds 2a and 2b. Read the following fields
from the new line, in order.

```text
Fault 1 0e 00000007 W protect 0000008003418000 0000008000001a4f
```

The decimal slot belongs to that Matrix. A question mark means no slot
was supplied. The hexadecimal vector and CPU error precede the reason,
fault address and instruction pointer. On x86 page faults, R, W and X
identify reads, writes and instruction fetches. A non-present mapping
shows `missing`. A permission violation shows `protect`. The raw error
preserves the other CPU flags. For other exceptions the address field is
dashes. Treat the console as diagnostic output only. Any console writer
can print text, and the parent still uses the kernel exit record to decide
recovery and what to tell a launch requester.

Run `ipc-test` and inspect `build/boot-harness-rs/ipc-test/serial.log`.
The [channels supervisor](../../../../source/distribution/lab/channels/process/shared.omg)
checks faults for writing a read-only mapping and executing a non-executable
one. The latter must have identical instruction and fault addresses.
Both probes require the original byte to survive. The formatter also runs
under `omega build --compare-tests --build-dir build/checks/fault source/platform/libraries/task-diagnostics/build.omg`.

[Resolve a component instruction address](../../../tools/hosted/diagnostics.md)
with the app's retained local build files.

## Standalone Omega process witness

[Source](../../../../source/distribution/lab/user-entry/)

[component/main.omg](../../../../source/distribution/lab/user-entry/component/main.omg) implements the platform `Program` entry. It validates the installed environment, yields, and runs [channel.omg](../../../../source/distribution/lab/user-entry/component/channel.omg) (messages and ownership), [shared.omg](../../../../source/distribution/lab/user-entry/component/shared.omg) (page ownership), [notification.omg](../../../../source/distribution/lab/user-entry/component/notification.omg) (wake rights), and [timing.omg](../../../../source/distribution/lab/user-entry/component/timing.omg) (clock rights and parking), then returns an exit status. [native/main.omg](../../../../source/distribution/lab/user-entry/native/main.omg) is the compiler's component consumer used only for packaging, never run directly on the host; the guest process enters through the platform's native startup adapter.

### Peer service interoperability

Follow the [connection witness](../../../../source/distribution/lab/user-entry/component/connection.omg) into the [peer harnesses](../../../../source/distribution/lab/omega-harnesses/process/).
The [pipeline witness](../../../../source/distribution/lab/user-entry/component/pipeline/main.omg) exercises overlapping requests.

### Independent service clients

The [service entry](../../../../source/distribution/lab/user-entry/component/service/main.omg) exercises a client independently of the desktop.

### Child admission

The [supervisor entry](../../../../source/distribution/lab/user-entry/component/supervisor/main.omg) drives child admission.
See the [original runs](../../../history/distribution/labs/tasks.md) for earlier peer configurations and exit codes.

## Supervision proof

[Source](../../../../source/distribution/lab/supervision/)

Start at [process/main.omg](../../../../source/distribution/lab/supervision/process/main.omg) for the individual supervision
roles built through [native/main.omg](../../../../source/distribution/lab/supervision/native/main.omg). Boot supplies grants.
Userspace decides when to launch, communicate, cancel and collect children.

### One boot for several scenarios

The [upstream profile](../../../../tools/boot/profiles/omega-matrix-upstream.json)
boots [a separate supervisor](../../../../source/distribution/lab/supervision/matrix/build.omg). Its [Matrix suite](../../../../source/distribution/lab/supervision/process/scenarios/matrix.omg)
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
clock. [Virtual launch contract](../../../spec/execution/components_and_matrices.md#virtual-clock-at-launch)

The [app suite](../../../../source/distribution/lab/supervision/process/scenarios/apps.omg) reuses the same runner for
[installed Colors, Notes and Background](apps.md#installed-app-scenarios). Each fixture
borrows just its own app launch. The supervisor can start the next fixture
only after it collects the previous one and recovers its budget.

The [runner](../../../../source/distribution/lab/supervision/process/scenarios/runner.omg) starts one fixture under ordinary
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

### Individual supervision roles

The [restart entrance](../../../../source/distribution/lab/supervision/process/restarts/main.omg) sends a shared command, waits for the
child fault, then collects the pending client reply. Its [client](../../../../source/distribution/lab/supervision/process/restarts/client.omg)
connects to 32 service instances in turn, checks four echoes, triggers a deliberate fault,
and observes peer closure. Each failed connection must return private-page, reader-page,
channel, and notification usage to baseline before replying. Stolen launch/child names
and stale endpoint names are tested for refusal. The [service](../../../../source/distribution/lab/supervision/process/restarts/service.omg)
always starts with fresh state.

[One-shot gates](../../../../source/distribution/lab/supervision/process/gates.omg) coordinate completion in [failure probes](../../../../source/distribution/lab/supervision/process/failures.omg)
and watchdog completion/idle probes, plus ready/start/done in [CPU tests](../../../../source/distribution/lab/supervision/process/cpu.omg).
They signal before sending a wait-only right through typed endpoint transfer, needing no
copied payload, shared page, or clock. The transferred right stays funded even if the
sender exits immediately; the receiver consumes and releases it. This is a test gate, not
a general message protocol or proof that a wake means app work finished.

[Sibling tests](../../../../source/distribution/lab/supervision/process/multiple.omg) keep one shared connection per child. A sibling's
pending reply stays intact while its neighbor is cancelled, reaped, and replaced, then
finishes without replay. Failed startup must leave the healthy connection working. Keyboard
readiness uses a gate so the raw input waiter keeps its clock-denied, clock-granted, and
exact timeout checks.

The [link graph](../../../../source/distribution/lab/supervision/process/links/main.omg) keeps four owner connections; the app opens three
shared provider connections, and each provider serves separate owner and app streams.
Sixteen replacements alternate the app and its providers. [Name probes](../../../../source/distribution/lab/supervision/process/links/names.omg)
check that unrelated clock and link names stay stable and previous instances fail. The
first non-probe command acts as the all-providers-live barrier, because starting the app
does not guarantee its providers have started yet.

These owners intentionally leave their final clients open until process exit instead of
closing them early. Closing them early would disconnect providers before the parent-death
cancellation test runs. Replacement clients close explicitly after child collection and
before reconnecting. Boot funds exact stream counts and checks that every surviving child
is cancelled and all heap and frames are reclaimed.

The [watchdog supervisor](../../../../source/distribution/lab/supervision/process/watchdog/supervisor.omg) keeps a closure request open
with its client while waiting on the hung child. The [client and service](../../../../source/distribution/lab/supervision/process/watchdog/main.omg)
open shared control, echo the instance ID, and prepare; the service then consumes a hang
request without replying. Four instances block and four spin with no syscalls. An
independent observer reports start and progress before the supervisor cancels the child.
The waiting client must see peer closure and finish that owner request. The 12-tick
deadlines, idempotent cancel, stale tickets, and blocked/runnable cancellation counts
stay checked. Transport maintenance can add extra timeouts, so all sixteen expected
child-wait timeouts are still checked directly.

Shared runtime setup currently requires clocks, so absent-clock checks live in separate
[clockless probes](../../../../source/distribution/lab/supervision/process/watchdog/probes.omg) started with no clock grant. They verify
that clock/CPU reads, timed task waits, timer-only and notification readiness waits, and
timed notification waits fail, while an untimed wait still consumes the original signal
afterward. This keeps absent-clock coverage without claiming the shared runtime works
without clocks.

The failed-admission self-loop checks that proposed endpoints stay usable after rejection,
so it still uses raw copied sends and receives. Raw stale-name probes in migrated tests
are likewise intentional permission checks. All app traffic in this fixture now uses
shared connections or payload-free notification gates; typed grant installation stays in
the kernel.

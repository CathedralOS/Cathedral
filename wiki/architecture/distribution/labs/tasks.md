# Task labs

[Distribution guide](../index.md) · [Specification](../../../spec/README.md)

For runnable commands use the [Omega test selector](../../../../tools/boot-harness-rs/README.md#choosing-a-test).
The Python commands and Rust comparisons below record earlier runs and are retired.

## Standalone Omega process witness

[Source](../../../../source/distribution/lab/user-entry/)

[component/main.omg](../../../../source/distribution/lab/user-entry/component/main.omg) implements the platform `Program` entry. It validates the installed environment, yields, and runs [channel.omg](../../../../source/distribution/lab/user-entry/component/channel.omg) (messages and ownership), [shared.omg](../../../../source/distribution/lab/user-entry/component/shared.omg) (page ownership), [notification.omg](../../../../source/distribution/lab/user-entry/component/notification.omg) (wake rights), and [timing.omg](../../../../source/distribution/lab/user-entry/component/timing.omg) (clock rights and parking), then returns an exit status. [native/main.omg](../../../../source/distribution/lab/user-entry/native/main.omg) is the compiler's component consumer used only for packaging, never run directly on the host; the guest process enters through the platform's native startup adapter.

Run from the repository root:

```powershell
python tools/omega-user/run_test.py --compiler path/to/new/omega.exe
python tools/omega-user/run_test.py --matrix --compiler path/to/new/omega.exe
```

The runner boots the same Omega ELF twice under the Rust kernel—with and without a clock grant—giving each process two transport objects, zero initial endpoints, one private page, and one reader page. It checks:

- Environment snapshot and yield return.
- Full 64-byte message transfer (including the last word) with intact send buffer.
- Refusal of a third channel while two use the quota.
- Closing both endpoints, refusal on retired senders, and quota reuse.
- Live shared views surviving producer release, keeping backing charged until the last reader closes, then allowing reuse.
- Wrong-type receives leaving grants queued, refusal of reader writes and retired handles, valid last-page access, and rejection of crossing/overflowing spans.
- Distinct delegated notification names, wait-only handles refusing signal, delivery, revocation, stale handles, and cleanup/reuse.
- Refusal of clock reads and parking without a clock grant.
- Two-tick deadline parking resuming at or after the deadline with a clock grant.
- Normal kernel exit status zero.

Two more boots restrict channels: zero channels must exit 102; one channel must close its first allocation and exit 109. Checks verify the kernel's exact exit report, not just guest log output. `--matrix` also boots the stock matrix with a clock and image funding but no service endpoints, checking that both cleanup and kernel exit report INVALID_ARGUMENT (`2^64 - 22`), including upper bits, with no app patches.

The packaging consumer's `main` never runs at boot: the linker exports `Program::run` as `omega_app_step`, and native `_start` calls it and passes its return value to kernel EXIT.

Artifacts and serial logs go to `build/omega-user/tests/<timestamp>/`. This exercises real guest process execution rather than mocked callbacks, establishing the syscall base for installed apps; the connection tests below cover cross-process shared IPC, while app tests and the desktop harness verify event loops.

### Peer service interoperability

`component/connection.omg` sends sixteen requests to the pure-Omega harness `Server` in `../omega-harnesses/process/peer.omg`, with alternating replies delegating notification rights. `component/connection_faults.omg` tests bad correlation, grant-only and frame-only timeouts, wrong-kind grants, and delayed valid pairs against adversarial peers. The parent also tests malformed setup and stalled handshakes, verifying memory, channel, and notification budgets return to baseline after every case.

```powershell
python tools/omega-user/connection_test.py --compiler path/to/new/omega.exe
```

Use the standalone-runtime compiler from [the build guide](../../../../tools/omega-user/README.md), not F5's older compiler. Logs go to `build/omega-user/connections/<timestamp>/`.

`component/control.omg` accepts the kernel-installed owner link from the harness `Client`, running sixteen requests for full payloads, BUSY while holding a request, replies, and duplicate-reply refusal, plus four fault cases (malformed OPEN, stalled handshake, wrong-type setup grant, copied request post-setup). The parent checks full budget refunds and requires both client and owner PASS markers; no environment endpoint substitutes for the real owner pair.

`component/services.omg` tests interaction acquisition against `../omega-harnesses/process/peer.omg`: valid grant, refusal then retry, missing grant, wrong notification role, nonzero reserved words, and a valid reply delayed past one park interval. Passing cases cache the grant, get a refusal for optional storage, and poll presentation on the same link. Provider checks exact packets and counts; parent checks all three resource budgets and the service PASS marker. These are live IPC tests, not a matrix launch.

`component/endpoints.omg` adds five endpoint cases: usable pair, second-part refusal with half-pair cleanup, wrong notification grant, corrupt reserved fields, and missing grant. `component/sealed.omg` sends a 6-byte immutable object over shared IPC; the harness checks payload and zero tail, and the sender checks that writes to sealed backing fail. `component/objects.omg` receives an immutable object after producer release and reads it after closing the link, testing exact bytes, page-end/overflow bounds, preserved tails, wrong-kind/expired handles, and rejected writes. Three more cases verify plain service, interaction, and endpoint paths reject and free unexpected objects. With full budget checks after each case, this covers 29 connection cases.

`component/construction.omg` adds case 30: builds a 46,080-byte image in 8 KiB chunks, seals it, and sends it to the peer harness, which verifies every word and the zero tail. It checks rejection of logical/physical overflow and writes via shared, sealed, or expired handles, plus explicit staging abandonment and a failed seal that frees quota for the full image. Client gets 13 private pages and provider 13 reader pages (mailbox plus 12-page image), reverse gets two each, and fixture root gets 16 each without altering kernel limits or the base runner.

### Independent service clients

Run `python tools/omega-user/connection_test.py --service --compiler path/to/omega.exe`. [service/main.omg](../../../../source/distribution/lab/user-entry/component/service/main.omg) serves two independent clients and owner control, parking on all live interests. Startup connects asynchronously, and the dispatcher holds or echoes sealed images and reports status to the owner (fixture policy, not platform limits). The provider is standalone Omega; [adversarial peers](../../../../source/distribution/lab/omega-harnesses/process/service.omg) speak v4 over the real kernel.

Thirteen scenarios test stalled setup, parent/sibling progress, held requests surviving other calls, disconnect cleanup, repeated image echoes, both grant/frame arrival orders, incomplete-pair timeout, mismatched/duplicate/zero grant IDs, undeclared attachments, and wrong packet families. Wrong generation or request-ID tickets cannot settle pending work, and a real ticket from another client fails even with identical generation and request ID. Reconnecting a replacement client into the same slot is not tested here yet.

After each failed client exits, the surviving client sends 3-page images, filling all five funded reader pages (with its own and the owner's mailboxes) so any leaked partial or held reader blocks progress immediately. Teardown must restore logical pages, physical frames, and notifications. The fixture funds three notification objects for its three links without changing kernel limits or desktop grants.

### Child admission

Run `python tools/omega-user/connection_test.py --admission --compiler path/to/omega.exe`. [supervisor/main.omg](../../../../source/distribution/lab/user-entry/component/supervisor/main.omg) is a standalone Omega supervisor with two lent launches. On owner commands decoded by [owner.omg](../../../../source/distribution/lab/user-entry/component/supervisor/owner.omg), [slots.omg](../../../../source/distribution/lab/user-entry/component/supervisor/slots.omg) admits peer workers via [admission](../../../../source/platform/libraries/user-runtime/admission/main.omg), fulfills service acquisition from preallocated offers, echoes requests, counts copied messages on the storage endpoint, and reclaims slots on exit or crash (two slots, echo, and status are fixture policy).

The [pure-Omega owner](../../../../source/distribution/lab/omega-harnesses/process/supervisor.omg) lends launches 1 and 2 to the supervisor at launch 0 (the kernel lends only toward lower task slots) and drives it over owner control across thirteen fresh-supervisor scenarios with full budget checks:

- Six sequential echo children in one slot under a 14-channel cap that any per-child leak exhausts.
- A storage child acquiring both endpoint halves, sending three copied messages that the supervisor drains, then echoing.
- Stopping an idle child (cancelled exit), then cancelling the supervisor with a live child for kernel subtree reclaim.
- One child crashing with a held request; another holding while six owner status calls succeed before stop.
- Refused admissions (no interaction, unsupported service bit, bad launch, bad/busy slot, busy launch) leaking nothing before a valid storage launch; stopping an empty slot refused.
- Every child refusal code (taken interaction, bad range/version/bounds/parts, unavailable contract, reserved words) and missing storage when ungranted.
- Six rounds submitting an echo child in both slots and collecting both through normal turns while answering owner status calls.
- Six immediate stops racing async publication so both pending rollback and already-created children release bundles for reuse.
- Killing the supervisor mid-async submission and reclaiming the child and all channels, notifications, and physical frames.

Scenario 13 gives async admission an invalid handshake clock after real publication: `Failed` must retain the task ticket and owner control with moved broker ends cleared, then collect across normal turns while serving a sibling and owner across six slot-reuse cycles with full budget checks—testing runtime error ownership without kernel fault hooks.

Separately, the kernel's staged-admission fixture holds construction at fixed points to test pre-publication cancel/withdrawal, retained results on bad copyout, and ensuring admission completion never wakes or overwrites a parent's unrelated blocked syscall. This live Omega test makes no timing assumptions about construction speed.

Owner command 5 submits nonblocking stop: the supervisor sets a stopping flag, calls `retirement::poll` once per turn, releases its bundle only after rollback or collection, and keeps answering the owner across six held-request stop/reuse cycles and six async-cancel races beside an active echo child. Command 6 submits and cancels before normal admission polling to exercise retained receipts regardless of whether publication won, reusing the slot six times. These test nonblocking task calls without assuming slow cleanup; the kernel fixture separately checks unrelated IPC waits during subtree reclaim.

Before connecting to its owner, [retirement.omg](../../../../source/distribution/lab/user-entry/component/supervisor/retirement.omg) builds a real bundle with an invalid receipt and checks that both polling and blocking release keep it alive (sending on a retained endpoint still succeeds), then repairs the receipt and verifies release invalidates the endpoint—separating rejected observation from completed rollback.

Peers use ordinary Rust v4 service bindings. This verifies runtime admission, offers, and reclamation without placing children, routing input, or claiming a full matrix.

#### Overlapping requests

[component/pipeline/main.omg](../../../../source/distribution/lab/user-entry/component/pipeline/main.omg) runs two Omega peers. The client sends a sealed input; the provider holds it while answering a second request, then accepts a third into the freed slot. The first reply returns after 150 ticks matched to its original request. The provider rejects forged tickets and duplicate replies while the other request stays live, and rereads the first backing after dropping the second reader. Both sides enforce the two-request cap. A side channel holds the provider before consuming request one so the client hits mailbox backpressure on an attached second request and retries safely without harming request one; a second case acks frame one while leaving its grant queued to test grant-slot backpressure. The healthy test also holds client reads until the provider hits a full reply mailbox, then releases the hold via an out-of-band word after draining old wakes; the provider waits solely for the reply-consumption wake and checks the ack sequence (an unfixed client fails with status 536), catching wake bugs hidden by tick polling.

```powershell
python tools/omega-user/connection_test.py --pipeline
```

The same peers inject peer close with two in-flight requests, unknown reply ID, duplicate completed ID while two others are active, and an orphan sealed reply grant (which must expire, free its reader, and close the link). The Rust launcher checks memory, frame, channel, and notification budgets after every case and repeats the healthy run. Fault injection stays in [pipeline/faults.omg](../../../../source/distribution/lab/user-entry/component/pipeline/faults.omg), outside the runtime.

This qualifies pipelined transport; the matrix still needs continuations that dispatch poll and visual replies by ID while tracking child and view generations.

## Supervision proof

[Source](../../../../source/distribution/lab/supervision/)

Start at [process/main.omg](../../../../source/distribution/lab/supervision/process/main.omg) for the individual supervision
roles built through [native/main.omg](../../../../source/distribution/lab/supervision/native/main.omg). Boot supplies grants.
Userspace decides when to launch, communicate, cancel and collect children.

### One boot for several scenarios

The [upstream profile](../../../../tools/boot-harness-rs/profiles/omega-matrix-upstream.json)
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

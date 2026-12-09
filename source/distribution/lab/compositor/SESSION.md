# Persistent input and hosting experiment

Three isolated pure-Omega apps retain their own desired state. The pure-Omega
display compositor draws their scenes, routes input and enforces delegated focus
and placement authority. The distribution supervises the session. This extends
the [drawing](README.md) and [pointer](POINTERS.md) labs; it is not a stable
desktop or Matrix contract.

From the repository root:

```text
python tools/boot-harness-rs/run.py --profile tools/boot-harness-rs/profiles/session.json --release --window
python tools/boot-harness-rs/run.py --session-test --timeout 60
python tools/boot-harness-rs/run.py --session-test --release --timeout 60
python tools/boot-harness-rs/run.py --session-test --release --startup-probes --timeout 60
```

Normal startup goes straight to APP ONE and HOST containing a clipped CHILD.
The on-screen instructions identify the controls; `KEYS` names the current focus
recipient, and the status line reports recovery. The white cursor follows the
mouse; the gold cursor belongs to the host. Clicking an input region gives its
app keyboard focus. Right-dragging inside HOST drives the gold cursor.

Destructive startup checks require `--startup-probes` (which selects
`distribution/lab/compositor/native-probes/main.omg`). Add `--pressure` to run
the [resource-pressure experiment](PRESSURE.md) alongside this session.

| Interaction | Result |
| --- | --- |
| Click ADD / CLEAR | Increment / reset that app's counter |
| Left / Right, then Enter | Select and activate a button in APP ONE or HOST |
| Enter in CHILD | Activate its selected button (initially ADD); the host delegated Enter only, so arrows do nothing |
| Drag below the counter | Move a dark square; capture keeps delivery with its owner outside the panel |
| Click a title or decorative background | No app input target or keyboard focus |
| F4 | Replace the compositor; all three app processes and their counters/drag content survive |
| F5 | Exit and replace the input source; cancel input and focus |
| F6 | Replace HOST; CHILD survives, hides while its host is absent, then is placed and authorized again |
| F7 | Ask HOST to click its own ADD through its synthetic pointer; keyboard focus stays unchanged |
| Escape | Cancel physical capture and keyboard focus |
| Hold left and right in APP ONE, with `--startup-probes` | Opt-in contained app fault; supervision replaces it |

## Follow execution

The [profile](../../../../tools/boot-harness-rs/profiles/session.json) supplies
separate app, display and input connections. Start at
[process/main.omg](process/main.omg), then
[supervisor.omg](process/supervisor.omg), which selects
[desktop.omg](process/desktop.omg). That coordinator admits participants,
establishes grants, optionally runs [probes.omg](process/probes.omg) (boundary,
wait-set, idle, and 8-repaint probes), then supervises health and recovery.
[session_client.omg](process/session_client.omg) waits, handles control and
input, and publishes desired state.

Across IPC, the pure-Omega
[compositor](../../../platform/services/display/process/compositor.omg)
dispatches requests, delivers pending waits and observes disconnects using the
[interaction contract](../../../platform/contracts/display/interaction.omg). The
pure-Omega [input source](../../../platform/services/input/process/pointer.omg)
owns PS/2 decoding and normalized source updates.

## Evidence and limits

The [QEMU test](../../../../tools/boot-harness-rs/qemu-runner/qmp_pointer_session.omg) injects real
emulated input, exercises counters and capture, replaces the compositor during a
drag, replaces HOST without killing CHILD, and replaces the input source while
Enter is held. It checks preserved app identities/state, child-only key rights,
synthetic focus isolation and every scanout pixel at several stages, plus 120
relative motion reports at roughly 100 Hz while dragging. The final image is
`build/boot-harness-rs/session-test/display.png`.

This profile has three app slots, two pointers and eight-event queues. It does
not implement text input/IME, USB, multiple seats, trusted prompts, arbitrary
service discovery or a production ABI.

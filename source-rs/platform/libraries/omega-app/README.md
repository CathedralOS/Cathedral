# Omega application host for the Rust reference OS

Start at [host/host.rs](host/host.rs): it opens the app's requested scoped connections,
dispatches one operation, and resumes the Omega app with the result.
[exchange.rs](host/exchange.rs) handles request serialization and frozen attachment
ownership; [attachments.rs](host/attachments.rs) stages larger outgoing objects.
[transfer.rs](transfer.rs) checks byte lengths before allocation or mapping.
[component.rs](component.rs) validates the native layout and borrows opaque app state.
This crate holds no Colors state, app schemas, rendering logic, or input policy.

Producer helpers live in
[app-host/main.omg](../../../../source/platform/libraries/app-host/main.omg). Consumers
are [Omega Colors](../../../../source/distribution/applications/colors/README.md),
[Omega Notes](../../../../source/distribution/applications/notes/README.md), the
[Omega chooser](../../../../source/distribution/applications/chooser/README.md), and
[Background](../../../../source/distribution/applications/background/README.md). This is
a temporary, synchronous x86-64 native bridge that a future Omega runtime can replace
while keeping the app's protocol behavior.

Acquiring storage opens one shared-memory connection owned by the host, keeping its
request sequence and immutable attachment ownership across calls. Any failed or
ambiguous call retires it without replay. The app's manifest and owner grant must fund
the notification, private mailbox page, and reader page; optional storage stays optional.
The host sets up shared broker transport before entering the app. Service acquisition
and interaction share one persistent `Services` client for moved endpoints and immutable
images. Acquiring interaction yields a separate notification wait right whose
signal/control rights stay with the matrix. Mixed waits consume input hints separately
from reply signals and dispatch owner control first. Lifecycle control uses
[OwnerControl](../user-runtime/server/owner.rs), which opens only the process's owner
port and holds each request until operation 7 replies—it discovers no links and ignores
claimed PIDs. Stock and Split owners start shared control at admission; the host
finishes that handshake before service acquisition or the first app step so slow startup
storage or drawing cannot trip its deadline. Losing owner control leaves input working.
See the [transport boundary](../user-runtime/connection/README.md).

## ABI 1

One System V entry point takes pointers to zeroed opaque state and a 4,096-word `u64`
packet. Packet word 15 picks state size (1), alignment (2), ABI version (3), or an app
step (0); queries never touch state. The host reserves up to 4,096 state bytes aligned
to eight and rejects incompatible layouts. Calls borrow buffers without retaining
pointers afterward. Packet and state use nine private pages charged to the app outside
its stack.

Each step returns an operation from the table below. Words 0-7 hold a 64-byte platform
request or reply; word 8 holds the outgoing or returned attachment byte count; words 16
onward hold up to 32,640 payload bytes. Word 9 returns transport status (0 on success),
separate from provider status in word 0. Word 11 sets the receive cap for storage BULK
or ENTRIES requests. Word 12 passes the task argument on the first step. Word 13
optionally caps WAIT in monotonic ticks (0 waits forever); word 14 is reserved. The host
clears word 11 before resuming the app. Wire IDs alone grant no rights.

| Operation | Host work |
| --- | --- |
| 0 | Exit normally |
| 1 | Acquire interaction, requested minimum/maximum version in words 0/1 |
| 2 | Acquire storage with the same version fields |
| 3 | Bind the granted storage scope; return `[0, realm, 0…]` |
| 4 | Storage request through `Scope`; retain its binding/deadline rules |
| 5 | Interaction exchange through the acquired pair |
| 6 | Wait for wake, owner control or the optional word-13 refresh deadline; word 9 is 0 for wake/refresh, 1 for control, otherwise a transport error; control bytes occupy 0–7, own CPU time occupies word 10 |
| 7 | Reply to the owner control message with words 0–7 |
| 8 | Write payload bytes to the app's existing diagnostic output |
| 9 | Append a payload chunk to a staged object; words 0/1 are total bytes and sequential byte offset |
| 10 | Discard the staged object, whether partial or ready |
| 11 | Read this task's existing monotonic clock; return ticks in word 0 |
| 12 | End the app with the error in word 0; the host returns it to the task entry without replaying the failed operation |

Storage BULK reads require a nonzero receive cap within packet payload size. Before
mapping, the host checks the returned byte count against that cap, the requested length,
and the received object's size, copies those exact bytes into the packet, returns the
count in word 8, and drops its reader right without exposing page padding. Unexpected
attachments, bad counts, and nonempty BULK replies lacking backing fail explicitly.
ENTRIES takes a limit of at most 51 80-byte rows with valid metadata, strictly ascending
object IDs after the cursor, and a final ID matching the reply cursor (empty listings
carry no attachment). Only declared rows are copied. Other incoming-object operations
are unsupported. The app still checks its own schema and revision; the host ignores
document contents.

Larger outgoing images use one staged object of up to 64 KiB from the app's private
budget. Chunks must be nonempty, contiguous, and within the declared total; overlapping,
gapped, or oversized chunks discard the transfer. Finishing freezes and unmaps the
object, and the next storage or interaction call consumes it with word 8 set to zero.
Partial sends and combined inline/staged payloads fail and free the object; allocation,
freeze, exchange errors, and exit also release it. Notes' 46,080-byte text bitmap uses
two chunks without inflating every app's permanent packet.

The host never looks up global services or exposes raw endpoint handles to Omega.
`Services` and `Scope` enforce supplied connections, versions, retirement after
ambiguous calls, and realm scoping. Each connection allows one in-flight call. Slow
interaction replies wait without replaying writes. Storage errors may hide a committed
write, so apps must reconcile. Frozen outgoing objects stay owned by the host until the
call returns, then drop; providers keep only their accepted read rights.

Owner control runs ahead of wake hints so input cannot starve lifecycle queries. Apps
control batching and wait timing. The host clears word 13 on entry; a refresh timeout
returns an empty wake, not an input event (the chooser uses this to poll asynchronous
task exits after the last surface wake). Dropping optional owner control leaves wake and
input active and does not change kernel parent-death teardown. This API guarantees
neither hard real-time scheduling nor memory safety for native code; the process sandbox
remains the trust boundary.

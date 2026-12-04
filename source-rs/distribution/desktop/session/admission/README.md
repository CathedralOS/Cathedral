# Bootstrap admission

[admission.rs](admission.rs) defines the F5 retry loop, display startup, root matrix
startup and policy, and physical input startup. The catalogue lab calls the same helpers
with its own storage-first setup.

Read [display.rs](display.rs) for the INFO handshake, screen dimensions, and background,
then [root.rs](root.rs) for funding and endpoint transfers. Both desktops use display's
bootstrap port for a short-lived shared configuration stream while leaving the root's
presentation endpoints untouched so the root opens its own stream. [Attempt](attempt.rs)
holds that configuration stream until root readiness, then drops it on commit or after
collecting failed tasks. The
[display configuration dispatcher](../../../../platform/services/display/compositor/configuration.rs)
allows only INFO, background, cursor enable, and text on the boot port—no scene
publication, input injection, or client grants—and replies using the original client ID.
Positional labs draw static labels over this port before starting the root. Root budgets
and code grants live in [funding.rs](funding.rs).

Each setup opens one [shared root control](../control.rs), checks HEALTH, and moves that
client into Session. The connector owns its raw endpoints on both success and failure so
`Attempt` never double-owns them. Setup can block here because the boot owner serves
nothing the root needs and display runs independently; setup and first HEALTH share one
300-tick deadline. Later shell, persistence, and positional-lab calls (including fault
probes and restarts) borrow that client, retiring it on failure without replaying writes.
Idle probes watch its lifetime endpoint without pulling replies out from under the shared
client. [state.rs](state.rs) keeps an optional untouched source pair: spawning the input
driver consumes it, while a failed spawn keeps it for rollback. Labs can instead turn it
into a shared client, after which driver startup refuses without launching a task; the
stall test drops that client and rebuilds its disposable tree before starting physical
input on a fresh pair. Negotiated transports never cross process boundaries as raw
endpoints.

[input.rs](input.rs) passes untouched source endpoints, opens a separate shared readiness
link, and checks an exact HEALTH reply. The
[driver](../../../../platform/services/input/matrix.rs) verifies that SPAWN, READ_PIXEL,
and BIND fail on its source stream, initializes hardware, and sends the initial pointer
before answering HEALTH. Its
[startup control](../../../../platform/services/input/readiness.rs) flushes replies until
owner closure (capped at 300 ticks), releases setup resources, and leaves delivery on the
source stream with no startup polling in the main loop. Both F5 and positional labs use
this flow. All waits here have a 300-tick cap; stored-program reads and volume recovery
use longer deadlines in shell and persistence.

[attempt.rs](attempt.rs) tracks partial startup: successful spawns remove moved endpoints
from its inventory while failed spawns keep them. Rollback collects input, root, and
display in order, then closes only remaining owner endpoints. [state.rs](state.rs) owns
the live session and its later teardown.

F5 gets two attempts before storage or users start. Rollback restores root process slots,
physical frames, and fixed page/channel budgets (the page/channel total exceeds the
owner's own per-account cap, so it cannot all merge back). The owner checks process
slots, physical funding/charges, page/channel limits, page/reader charges, dynamic
handles, and notification objects/rights against baseline; failed cleanup is a fatal
invariant error, not permission to retry.

If retries run out on root or input failure, the owner can still use the display launch
grant and bootstrap port to show a static restart message without a matrix, input, or
storage, blocking while display stays up. If display itself fails, the error logs only
to serial and init exits. Replacing a driver for a live user is handled separately and
never tears down a running session here.

`bootstrap-*` features and `startup_probe.rs` files exist only for fault testing.
`bootstrap_test.py` tests early exits, stalls, bad replies, and post-staging refusals
before endpoint moves. Display, root, and input fixtures separate bad setup from bad
INFO/HEALTH after setup, and successful probes verify that scene publication and input
injection fail on bootstrap display control. Ordinary builds exclude all of these, and
hardware initialization itself is not exhaustively fault-injected.

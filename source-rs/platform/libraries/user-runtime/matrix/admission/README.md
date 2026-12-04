# Matrix child admission

Start at [admission.rs](admission.rs): it reads the launch's control port, builds a
startup bundle, moves child endpoints with `spawn_tree`, and connects control.
[connections.rs](connections.rs) allocates channels and notifications and separates
parent ends from transferred child ends.

If allocation fails, already-created channels close (including if wake-notification
creation fails afterward). If spawn fails, the parent still holds all child endpoints,
so rollback closes both sides. After a successful spawn, child endpoint names are gone
from the parent; if connecting control fails, rollback cancels and collects the child
before closing only the parent ends.

Success returns `Admitted` with the task, control pair, interaction pair, wake source,
and optional storage and producer pairs (positional admission omits the producer pair).
The child reads the three- or five-endpoint environment via [matrix.rs](../matrix.rs).
The caller must register the parent endpoints and grant local view and storage rights;
this helper grants no placement, storage scope, or management rights.

Callers also own executable choice, funding release, launch loans, slot selection,
teardown order, and recovery; Drop never cancels a child. Call `close_connections` after
task cleanup and server detachment. Drop any shared control client first; cleanup
ignores only BAD_HANDLE for its already-closed, never-reused endpoint names. Stock
matrix keeps its own explicit cleanup.

The [stock admission coordinator](../../../../../distribution/matrix/service/children/admission.rs)
uses this helper for template, catalogue, and stored-object launches. The
[independent matrix](../../../../../distribution/lab/matrix-composition/matrix/children.rs)
uses three launch loans with no stock policy; its QEMU test checks busy-spawn rollback,
partial-channel rollback, replacement, and subtree cleanup (control-connect failure
cleanup is kept from stock but not separately fault-injected there).

`spawn_brokered` installs only the request/reply pair; remaining child endpoints and a
notification wait right stay in `services::Offer` until acquired or cleaned up, while
the owner keeps signal/control rights. Callers hold local input hints until
`Offer::interaction_ready`, then signal the notification. `close_connections` closes the
notification and frees remaining rights, including unacquired wait rights. The
notification replaces one queue at the same object charge, with a separate local
handle-metadata cap. Positional startup still uses a copied wake queue. Stock hosts with
separate storage use brokered admission for static catalogue and launch grants, keeping
interaction/storage offers and letting root recovery and nested labs acquire wake
notifications through the broker. Legacy probe images and combined-stream fixtures keep
the positional API; see [the bootstrap contract](../../../../contracts/services/README.md).
An offered input producer adds two channels kept separate from interaction and storage;
the provider must register that pair, grant bounded production, and keep its reply queue
empty until both ends transfer. Allocation, spawn rollback, and teardown cover both ends.

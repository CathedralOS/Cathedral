# Independent matrix composition

This proof boots a standalone matrix executable with three equal virtual input regions.
It has no launcher or app roles, saved desktop configuration, framebuffer, storage
provider, or dependency on the stock matrix contract. The layout checker rejects any
stock distribution imports.

Two matrix implementations run this proof. The standalone
[Omega matrix](../../../../source/distribution/lab/matrix-composition/README.md) is the
migration target; this Rust program is the reference baseline. Start at
[matrix/main.rs](matrix/main.rs), then [matrix/session.rs](matrix/session.rs). It picks
its layout and serves three peers through the
[runtime server](../../../platform/libraries/user-runtime/server/server.rs).
[Shared local commands](../../../platform/libraries/matrix/world/commands.rs) handle
owner placement, revocation, and trusted-source input. Child packets enter
`World::request`, identified by their accepted endpoint. The stock F5 matrix calls the
same commands behind its own authentication and policy layer.

The [proof entrance](main.rs) picks either the [supervisor](proof.rs) or a
[child relay](peer.rs). The supervisor lends three launch grants to the matrix, so only
the matrix starts and controls those children. The Rust matrix's
[children.rs](matrix/children.rs) calls
[shared runtime admission](../../../platform/libraries/user-runtime/matrix/admission/README.md)
to install one scoped broker connection, with no static peer links. The proof checks
local views, malformed and forbidden requests, input confined to the third region,
revocation, and connection replacement. Replacements never inherit old grants, and
unrelated peers keep their views. Relays hold no launch grants, device rights, or peer
links. Sixteen busy-spawn failures and sixteen partial-allocation failures preserve
object charges and notification-handle counts. Sixteen replacements reuse the middle slot
without disturbing siblings. Killing the matrix reclaims its whole subtree and returns
the launch grants so a new matrix can start. The Rust matrix also verifies that a full
notification-handle table fails wake creation after channel allocation and unwinds
cleanly across sixteen attempts.

Every peer exercises the
[service acquisition contract](../../../platform/contracts/services/README.md). Only the
third peer can acquire storage; those endpoints test transfer and cleanup, not a
filesystem or storage provider. Unknown or ungranted services, incompatible versions, and
forged identity fields fail. Repeating wire acquisition never duplicates a transferred
right; repeating runtime calls returns the cached binding. Sixteen cycles cancel a child
before acquisition or mid-transfer, then replace it without draining siblings' budgets.
Peers verify that the wake handle is a wait-only notification (cannot signal or close it)
and yields one local handle despite repeated cached reads. The Rust matrix gets thirteen
transport allowances: eleven for three children's channels and notifications, plus two
spare for partial-allocation rollback.

The `omega-matrix` feature switches [main.rs](main.rs) and the peers to the shared v4
protocol that the Omega matrix speaks; without it, they use copied broker and control
packets for the Rust matrix. Both Omega profiles enable that feature on every target. It
also enables surface and input-model checks served only by the Omega matrix: surface
ranges, names, clipped and translated paint, refusals, frame handshakes, visibility,
replacement erasures, registered channels and groups, selection, input directories,
descriptions, retirement, producer grants, capacity limits, cursor preferences, layout
controllers, placement snapshots, management grants, and launch receipts.

The lab routes owner probes to a child by putting `(slot + 1)` in the opcode's high
32-bit word and the operation in the low word. This is test-only orchestration, not a
platform protocol. [probes.rs](matrix/probes.rs) waits asynchronously so a probed child
can still call its matrix. An expired or failed probe stops the proof rather than running
stock recovery.

From the repository root:

```powershell
python tools/boot-harness-rs/matrix_composition_test.py
python tools/boot-harness-rs/matrix_composition_test.py --omega
python tools/boot-harness-rs/matrix_composition_test.py --upstream
```

The harness uses separate firmware and ESP files and no disk. This is a headless
architecture check, not another desktop; F5 still runs the normal desktop. Drawing,
storage forwarding, and custom dynamic-reservation policies stay in the stock matrix
until another consumer needs them.

## Parent-backed proof

`matrix_composition_test.py --upstream` selects a separate profile with the
`upstream-proof` feature. Start at [nested/nested.rs](nested/nested.rs): it runs a real
[parent provider](nested/parent.rs) that starts the Omega matrix and lends three leaf
launches. [behavior.rs](nested/behavior.rs) exercises both IPC hops. The parent uses the
platform World without mutating the inner World or faking leaf replies. It connects owner
control right after startup and serves the matrix's broker only while an owner call is in
flight, so the Omega matrix accepts owner control before opening its broker.

The parent grants a 240x450 region at offset (100,80), Enter-only keys, and four of its
eight surfaces. The matrix splits that into three 240x150 regions. The proof checks
coordinate translation, queued key edges, withheld keys, forbidden child commands,
shrink/revoke/regrant, and stale-epoch refusal. With the Omega matrix it also checks
clipped and placed leaf paint, withdrawn frame demand, erasures before revocation, and a
parent-registered described channel reaching the leaf and later draining its channel and
group retirement one poll per event. It repeatedly kills the matrix with live leaves and
verifies full cleanup. Finally, the parent exits with a live subtree and the root
supervisor restarts the whole tree from the returned launch grants.

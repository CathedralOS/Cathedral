# Rust implementation map

Installed [chooser](../source/distribution/applications/chooser/README.md),
[Background](../source/distribution/applications/background/README.md),
[Colors](../source/distribution/applications/colors/README.md), and
[Notes](../source/distribution/applications/notes/README.md) run as standalone Omega
processes over the common Omega user runtime for scoped service transport, owner control,
and bounded attachment handling. F5, Split, and nested desktops run these binaries while
test probes keep Rust hosts (x86-64 native adapter). Kernel, matrix host, and platform
services remain Rust as distribution logic moves to Omega.

[Omega UI](../tools/omega-ui/README.md) is a reusable userspace library: apps compose
rows, columns, and controls via a checked frame API while native Omega code handles
widgets, editing, motion, layout, and pixels. Independent fields keep separate state,
stale nodes and invalid frames fail, and the scoped presenter atomically creates, updates,
and retires regions. The demo runs as a standalone pure-Omega process
(`source/distribution/applications/omega-ui/`) calling
`source/distribution/libraries/omega-ui` directly with no Rust host wrapper or external
UI repo needed.

The initial backend targets x86-64 with grayscale Inter and ASCII input. Program objects
allow up to 1 MiB without raising aggregate private/reader caps or root quotas. Physical
funding still gates allocations; the image ledger tracks funded page tables without a
duplicate admission cap, and storage shares its private pages between cache and replies.

Notes and Colors acquire interaction and storage through a
[scoped startup broker](platform/contracts/services/README.md) selected from sealed
imports, while older binaries keep legacy startup. Stock and independent matrices both
use platform acquisition with no kernel locator: required imports gate launch, optional
ones may be absent, and normal calls run straight over acquired links. Provider startup
stays eager; discovery and dynamic grants are not implemented.

This map links implemented mechanisms to their consumers, tests, and limits. See the
[lab guide](README.md) for ABI/build details and [Owner questions](../OWNER_QUESTIONS.md)
for open design choices.

The [matrix input entrance](../source/platform/libraries/matrix/world/input/input.omg) separates
four bounded channels from focus groups: F5 puts keyboard and pointer in one group,
nested matrices preserve group membership and event order, and capture/button edges stay
channel-local. Owner control registers and retires channels/groups, freeing slots once
retirement drains, with separate local vs. inherited names. Child producer grants reserve
channel quotas, isolate groups, and clean up on disconnect; nested hosts negotiate
upstream caps before reserving local producers and widen them again after retirement.
Manifest/owner offers allow separate producer endpoint acquisition with interrupted
handoff and disconnect cleanup (ordinary apps unchanged).
[Split](../source/distribution/applications/split/README.md) runs a producer via AUTO with its own
focus and cursor (ended by STOP or resize). Disposable variants verify held-input
retirement, producer loss, per-channel overflow isolation, fresh input afterward, and
non-reused IDs across cold reboot. A scoped input directory lists only channels routed to
the receiver with revision-checked snapshots and retiring rows, exercised by the runtime
and Notes fault observers. Immutable friendly labels and advisory pointer/key categories
arrive once per receiving edge before first input and stay queryable under the directory
revision (virtual hints, not verified device IDs). General controls, mutable labels, and
shared read-only registries remain unimplemented.

The [surface path](../source/platform/libraries/matrix/world/surfaces.omg)
draws a bounded transparent arrow via normal surface rights, clipping, stacking, and
atomic commits with no full-screen buffer (used by Split's AUTO). General cursor settings,
suppression, and verified attribution remain unimplemented.

## Default desktop

F5 and `python tools/boot-harness-rs/run.py --release --window` share
[one composition](distribution/profile.json). Boot opens a user picker: NEW copies the
template subtree, and clicking a user starts its matrix whose bottom taskbar (a second
chooser) launches installed apps across the full screen after retiring the boot picker.
Launches can withhold storage: Notes runs with TEMP NO SAVE, while Colors fails missing
required storage (the normal launcher has no toggle).
[Declared imports](platform/contracts/imports/README.md) resolve before store launch.
Notes stores up to eight notes on the database disk (duplicates share content via store
copy); app X offers Save / Discard / Cancel, while sibling CLOSE requires a clean LOSS.
The launcher's separately granted END APP can stop a hung app after warning (default
Cancel) using a task-bound ticket (stale/revoked tickets fail), tested by
[management_test.py](../tools/boot-harness-rs/management_test.py) with a spinning app and
restarted launcher (not a protected global escape). Colors saves its color. Programs live
as objects in the store, launched from realms and granted their own subtrees so state
nests under code and users. See [the distribution map](distribution/README.md).

After launcher retries run out, the owner's boot recovery binary appears in the strip:
Try Again requests one retry over its current link while keeping the app and layout, with
no storage, layout, management, or child rights (and its own crash triggers no retry).
[launcher_recovery_test.py](../tools/boot-harness-rs/launcher_recovery_test.py) verifies
pointer/key retries, repeated failures, drafts, and cold persistence.

Live storage replacement polls readiness without blocking the desktop owner and regrants
only after readiness succeeds.
[provider_live_test.py](../tools/boot-harness-rs/provider_live_test.py) keeps Notes alive
through precommit/lost-reply failures, exhausted retries, and readiness timeouts, checking
editing, failed-save close protection, reconciliation, and cold-open contents (an
exhausted live session still needs a manual storage-retry button).

`python tools/boot-harness-rs/desktop_test.py` tests this default image with physical
input, copied users, exact text/status, duplicates, switching, repeated restarts, cold
reboot, and independent host-model record checks. Older profiles stay focused fault
tests. This is one chooser and up to three apps per user, not general app installation or
a full window manager.

## Interface ownership

`distribution/matrix/` owns the stock matrix binary, saved desktop layout, launcher
recovery, five-child control router, and its extension wire/config formats in
`contracts/`. [Omega matrix world](../source/platform/libraries/matrix/world/README.md) owns shared state for caller-selected child
counts and layouts (tested with 3-child visual and 4-child headless suites with no
distribution imports), though the stock IPC loop still targets five children rather than
a generic server runtime. The
[independent three-peer matrix](distribution/lab/matrix-composition/README.md) verifies
local input, revocation, replacement, and subtree cleanup over real IPC using the runtime
server and shared local commands with no stock code (rendering and upstream forwarding
stay outside that proof).

The old universal contracts crate is gone: [kernel contracts](kernel/contracts/README.md)
define syscalls, pages, and framebuffer records;
[platform contracts](platform/contracts/README.md) define service messages without
importing providers. Display requests and kernel framebuffer info have separate owners,
core owns its [boot memory inventory](kernel/core/memory/inventory.rs), platform's
[block-device library](platform/libraries/block-device/README.md) owns the storage trait,
and distribution keeps session messages.

The layout checker lets userspace import kernel contracts, blocks kernel implementation
imports, prevents contracts from importing providers, and keeps platform protocols out of
kernel dependencies—changing code ownership only, not syscalls, wire bytes, or disk formats.

## DBFS storage-layout investigation

The [foundation proposal](../wiki/proposals/0002_dbfs_storage_foundation.md) separates
object IDs, immutable content, and physical placement with database-engine candidates
(realms need not use 2PC; durable watchers need not use CRDTs). Identity/aliasing,
dedup/erasure, retention, and isolation stay in the owner queue with no production engine
or disk format picked yet.

The [host layout lab](../tools/storage-lab/README.md) compares flat manifests against
fanout-32/128 copy-on-write chunk trees at 4/16/64 KiB across 270 cases (inline blobs,
range edits/reads, copies, shifts, batches, snapshots), verifying payload and state
equivalence plus 13 boundary tests. At 4 KiB, an aligned small edit writes 4 KiB payload
and 81,937 bytes of flat metadata vs. 2,212 bytes for tree-32; cold range reads trade
metadata size against dependent lookups.

The [engine comparison](../tools/storage-lab/engines/README.md) tests 48 cells on redb
and SQLite DELETE/WAL with ordered scans, reopen checks, and nine crash/capacity tests
(measuring logical extents and redb writes/syncs, not physical disk blocks). Batching 64
adjacent 4-KiB tree-32 edits drops redb writes from 3,960,832 to 65,856 bytes and syncs
from 64 to 1.

redb 4.4.0's `no_std` backend compiles for bare-metal x86-64 and ARM64 with a bounded
guest adapter (no production engine chosen yet). The
[redb stress lab](../tools/storage-lab/engines/stress/README.md) tests competing
revision-checked writers, whole-batch refusal, pre-transaction preparation, and two
bounded-queue latency workloads beside a bulk importer and active readers (atomic bulk
commits trade latency differently from separate writes; no auto-splitting policy).

All 150 simulated crash cuts recover clean old-or-new records with valid references, and
four commits survive immediate volatile-state loss. Dropping an old reader permits 289
replacements under an unchanged 16,846,848-byte cap before capacity refusal, reboot, and
a fresh replacement (no-reader vs. pinned-reader reach 2,109,440 vs. 16,846,848 bytes).
The [admission lab](../tools/storage-lab/engines/stress/admission/README.md) reserves
bytes/counts before preparation, rejects oversized atomic batches, and alternates
producers across 384 publications with full refunds (232,192-byte peak across 11 calls,
not a total-RAM or latency guarantee). Controlled arrivals, longer fault runs, recovery
failures, and metadata queries remain open; the guest private catalog is unchanged.

The [volume bootstrap lab](../tools/storage-lab/engines/volume/README.md) puts redb in a
fixed-capacity raw region with two checksummed envelope copies (volume ID, version,
geometry, format state, logical length). Formatting requires blank space and marks ready
only after durable init; open refuses bad or unfinished volumes without recreating them.
Checks cover exclusive ownership, capacity refusal, reopen, neighbor safety, and 501
crash cuts across format, publish, and compaction (length changes update only the
envelope, zeroing nothing at runtime; no GPT/EFI, installer, or disk ABI yet).

The [shared volume boundary](platform/libraries/storage-volume/CHARTER.md) provides an
allocator-free byte/sector adapter and envelope codec validating full IO ranges, keeping
partial-sector neighbors, and halting after uncertain write/flush failures. A guest
fixture checks host-formatted redb over ATA across four boots (cold reopen, single-copy
recovery, both-copy refusal, full-image comparison), separate from the
[database runtime proof](distribution/lab/database/README.md).

That runtime proof installs a 256 KiB heap from private pages, checks exhaustion and
reclamation after leaks and a fault, commits three records via no_std redb and ATA, kills
QEMU while open, cold-recovers revision 2, and verifies both revisions independently on
the host while checking untouched guards (without simulating host disk-cache loss).

Shared admission now permits 240 image pages in the 1 MiB window, a guarded 32 KiB stack
(needed for unclean recovery), 288 admission frames, and 128 private/reader pages, using
fallible per-task/per-object ledgers instead of fixed arrays and a u128 write mask. The
kernel stays engine-agnostic and the catalog format is unchanged; engine/worker build
size-optimized without debug_assert! (explicit fixture asserts stay on).

## Private content through ordinary IPC

The [content publication proof](distribution/lab/objects/README.md) runs a database
provider with two clients on disjoint roots, atomically storing BLAKE3 chunks/manifests,
revisions, events, and quota ledgers verified by an independent host model, with no disk
grants, root selectors, or raw hash lookups exposed to clients.

Cold recovery restores acknowledged content before one-byte edits; stale, oversized, bad,
and over-quota calls write nothing. A 224 KiB heap, 8 output pages, and 4 reader pages
bound the provider, with sealed bulk reads avoiding 40-byte copied chunks, BUSY on reader
exhaustion, and reuse on release (backing stays provider-funded until the last reader
drops; fairness and funding transfer remain open).

Two durable root pins and bounded collection preserve pinned revisions and reclaim dead
content (validating <=3 closures, scanning <=24 KiB root budget, deleting <=8 records per
pass atomically). Host tests complete 600 8-KiB replacements in ~1 MiB beside unrelated
data, and three guest boots test pins, collection, bulk pressure, and cold recovery
(bounded reuse evidence, not a full-volume GC or watcher guarantee).

The [object store](platform/libraries/database-objects/README.md) arranges numbered
objects per root in a tree, sharing chunks/manifests within a root so copies and subtree
copies write only heads, events, and edges without reusing IDs. Auto-collection runs
under quota pressure before writes (explicit collection always runs), scanning only
metadata and a key-only chunk index. Objects cap at 256 KiB and roots at 2 MiB—big enough
to store desktop programs. [storage/main.rs](platform/services/storage/main.rs) speaks
one [object protocol](platform/contracts/storage.rs) (64-byte packets + sealed
attachments); the legacy sector catalog remains only for the status demo.

Matrices forward that protocol and its attachments at every level: Notes writes whole
documents, reads sealed objects, and duplicates via store copy; Colors saves its object.
Two cold boots and a host oracle check saved colors, notes, and exact records including
shared duplicate manifests (desktop database runs require release mode under TCG). Apps
keep confirmed state on failed saves, show an unconfirmed mark, and reconcile via
readback before mutating again. Tests cover startup timeouts, pre/post-commit provider
cuts, exact revisions, and a live sibling. Distribution replaces dead/stalled providers
and retired streams (up to three restarts per session, then offline while apps stay
alive), re-establishing root links on regrant; lost app transports require app restart
and bad media fails closed.

The database desktop is a CLI/F5 option with its own disk (created if absent). Opt-in
traces break down app/matrix round trips, queueing, collection, commit, and ATA waits
without claiming latency bounds; slow-build latency and production restart policy remain
open.

[Notes](../source/distribution/applications/notes/README.md) tests physical text input, cursor
edits, whole-document saves, draft-preserving reconciliation, duplicate/switch, and exact
cold glyphs (240-char limit is the app's choice; matrix reader budgets hold old and new
bitmaps during replacement).

One intermittent early ATA busy timeout remains undiagnosed; the driver now logs opcode,
phase, LBA, status, ticks, and polls, and optional QEMU tracing logs block events, though
instrumented runs did not reproduce it.

## Resumable storage and provider recovery

Child storage calls yield back to the matrix loop while waiting: separate root links keep
input and sibling drawing moving during blocked saves, and nested desktop matrices get a
separate catalog pair in their [named startup bundle](platform/libraries/user-runtime/matrix/matrix.rs)
so siblings still handle input and repaint (legacy headless fixtures keep shared streams,
and owner grant/revoke and teardown aborts stay synchronous). See
[storage forwarding](distribution/matrix/service/parent/storage/storage.rs),
[pending replies](distribution/matrix/service/parent/storage/pending.rs), and
[deferred stream policy](distribution/matrix/service/deferred.rs).

The [desktop stall proof](distribution/desktop/lab/stalls.rs) gates writes pre-execution
and post-commit; its [nested peer](distribution/desktop/lab/stalls_peer.rs) checks input
and repaint while blocked, survival across revocation, provider restart, and writer exit,
timeout + late reply, refusal to reuse a live link, and fresh grants (unacked writes
reconcile by readback, never auto-retry). Root storage loss revokes that binding without
killing display/input; separate parent catalog loss retires only that stream and its
grants; legacy shared-stream loss stops the nested matrix.

[Provider recovery](distribution/desktop/lab/providers.rs) kills input and display: input
loss cancels focus while apps survive; display loss stops the root, and distribution
rebuilds adapters and the tree from reclaimed funding and restores saved colors (lab
restart policy, not trusted recovery UI).

The arena holds 15 task accounts, 96 dynamic channels (92 per account), 48 dynamic
handles, and a 32-handle wait cap (u16 account masks), with five desktop slots, manifest
caps, and 512 KiB kernel heaps. Host tests cover high-account isolation, startup bundles,
exhaustion, and cleanup. Later database milestones raised admission limits inside the
1 MiB window and replaced the u128 write mask with per-backing records; supervision and
IPC boot labs sequence suites cleanly after unwind to stay within the kernel stack cap.

Validation passed host tests, budget tests, x86_64/ARM64 Clippy, x86 debug smoke, ARM64
portability, traced debug desktop, release desktop with faults/rebuilds/cold reboot,
9-process pressure (~75 s destructive startup), and headless storage.

## Responsive publication and persistent desktop

Each visible matrix app gets a private delegated catalog, saving colors before painting,
reloading on restart, and recovering across QEMU runs (`build/boot-harness-rs/matrix-desktop-storage.raw`
for window boots; disposable disk with `first-boot-serial.log` + `serial.log` for
`--matrix-desktop-test`). See [desktop recovery](distribution/desktop/lab/recovery.rs)
and [app state](distribution/applications/colors/session/state.rs).

[Publication](distribution/matrix/service/parent/presentation.rs) yields to the service
loop while letting local reads run and buffering one dependent event per stream in FIFO
order so geometry stays fixed mid-commit (owner storage, placement, creation, and some
refreshes stay synchronous). Compact `PRESENT_RECTS` packs 1-2 rectangle updates per hop
atomically (bad packets publish nothing, sharing retry history); images and larger batches
use BEGIN/stage/COMMIT.

Compact presentation cut diskless pressure key-to-repaint from 710 ms to 130-280 ms (host
input-to-scanout 391-563 ms vs. 766 ms); combined storage/pressure runs measured 687-766
ms host / 180-270 ms guest (diagnostics only, not guarantees; scheduling and provider
funding did not change).

## Atomic matrix presentation

Recursive desktop presentation supports bounded atomic transactions (4 retained surfaces,
staged sealed readers, all-or-nothing commit, connection/view-scoped latest-commit retry),
verified by host tests and release desktop pressure tests; see the
[matrix charter](distribution/matrix/CHARTER.md). Persistent batches and compositor
staging sit in static process storage with const input-queue init so debug builds fit
within stack/image limits without widening kernel caps.

## Recursive storage delegation

[Matrix storage scopes](../source/platform/libraries/matrix/world/scopes.omg) pass private
object roots or subtrees through the matrix binary (which becomes storage root solely by
holding provider links). Realms are attenuated views; matrices attenuate them. Each hop
checks connection and revision and stamps its scope for the provider to enforce; full
scope packets fold only after an upstream containment proof (rechecking revision before
forwarding, relying on immutable parents and never-reused IDs) under one absolute
deadline that never grows with depth. Siblings get independent IDs and revisions, provider
ops are atomic so revocation leaves nothing staged, and ancestor regrants never auto-revive
descendants. `--matrix-storage-test --release` tests boundaries, two-hop copies, confined
realms, subtree copies, and restarts; read-only rights and per-subtree quotas stay open.
`RUN_OBJECT` reads and launches an object on the matrix's binding with its read-only root
subtree; child `LAUNCH` does the same through the child's binding into an owner-opened
slot; `CLOSE` stops it only after a clean recursive `LOSS` survey (any dirty, busy,
missing, or failed reply keeps the subtree; slow replies hit probe limits without killing
the child; LOSS is advisory and never freezes edits).

## Userspace register and interrupt grants

The [device boundary](kernel/core/user_tasks/devices/README.md) supplies local
byte-register rights, masked IRQ wakes, and revocation on release/exit/fault/cancel. A
userspace COM2/IRQ3 UART driver tests loopback, bad register/name denial, and restarts
after faults and blocked waits (COM1 stays privileged diagnostics; PC filters stale PIC
edges after reset; protocol logic runs in userspace; full heap/frame cleanup checked).
This covers mediated ports, exclusive grants, and boot-lab wiring—not discovery, MMIO,
DMA/IOMMU, shared IRQs, or device transfer (ARM rejects PC grants; PS/2 and ATA stay
restricted).

`event::wait` waits on a bounded mix of IPC receivers, IRQ notifications, and a deadline,
verified by release smoke for IRQ readiness, non-consuming checks, full-set validation,
timer sleep, idle IPC shutdown, and cancel/restart cleanup. Validation passed host tests,
UEFI Clippy on both targets, x86 debug/release smoke (`--timeout 90` for debug), ARM64
release boot, and release session focus/drag/recovery.

## Kernel image protection

Both ISAs enforce RX kernel code, RO/NX constants, and RW/NX mutable memory after
switching to owned tables, strip execute bits from firmware mappings, and enforce image
permissions and NX on physical aliases (including heap and stacks). See the
[protection guide](kernel/arch/memory/README.md). Seven fault boots per ISA verify text/
data writes, virtual/physical heap/stack execution, and stack guards; host tests verify
invalid layouts, large-page aliases, and bad PE headers; full x86/ARM suites and matrix
desktop pass. Trusted kernel code is still not isolated from page tables or writable user
loading aliases.

## Transferable sealed memory

[Shared objects](kernel/core/user_tasks/memory/README.md) transfer over ordinary IPC as
local unmapped read rights without copying backing bytes; queued rights charge recipient
quotas, and retained rights pin their original sponsor even after producer exit. Both
CPUs verify a 3-process chain, unmapped forwarding, checked copyout, read-only faults,
and full cleanup. Desktop bitmaps submit once, stay unmapped across matrix hops, clip
with original stride, map only in the compositor, and release ancestor refs before
returning child funding. Writable streams, sponsor transfer, decoding, and GPU import
remain open; bounded multi-surface commits are implemented.

## ARM64 portability proof

The [ARM64 backend](kernel/arch/isa/aarch64/README.md) boots through UEFI on QEMU virt,
sharing core admission, scheduling, IPC, supervision, private/shared pages, reclamation,
and trusted kernel threads (guarded stacks, preemption, dynamic spawn, rollback). Debug
and release tests verify preemption, SIMD preservation, EL0 isolation faults, producer
exit with a live reader, and every frame-failure boundary (`--kernel-only` runs kernel
threads without a user ELF):

```text
python tools/boot-harness-rs/arm64/run.py --release
```

This is a headless single-CPU board proof; desktop, PC drivers, and full CPU-budget
stress stay x86-64.

## Shared core and machine boundary

The [address-space owner](kernel/core/user_tasks/address_space/address_space.rs) owns
image loading, checked copies, frame accounting, rollback, and borrowed-region tracking
for both CPUs, while backends implement translations, registers, and assembly; see
[the machine boundary guide](kernel/arch/README.md). `kernel/arch/isa` (selected by
`isa/isa.rs`) holds CPU logic behind `arch/lib.rs`, register probes stay in boot lab, and
`kernel/arch/board` owns PC ATA/PS2/PIC/PIT and virt PL011/GICv2/UART/exit windows. Core
still checks grants, buffers, and blocking, and ARM omits dummy PC devices with static
dispatch. Host tests, UEFI Clippy, x86/ARM64 smoke, and desktop recovery all pass;
borrowing heap-exhaustion bookkeeping fixed debug ARM stack pressure so both backends
keep guarded 64-KiB stacks.

## Current integrated path

Default [distribution policy](distribution/desktop/session/shell/shell.rs) starts display,
input, storage, and a funded root matrix (slot 1 menu, slot 0 workspace matrix holding
the active app), both running [service.rs](distribution/matrix/service/service.rs) while
only root touches physical input and compositor output.

```powershell
python tools/boot-harness-rs/run.py --release --window
python tools/boot-harness-rs/desktop_test.py
```

F5 runs the first command: pick Notes or Colors, click the workspace to focus (Notes F1
save/check, F2 reload; Colors Enter). One workspace app runs at a time, dirty notes block
switch/close, and `desktop_test.py` checks replacement and cold reboot. Older
`matrix-desktop.json` (`--matrix-desktop-test --release`) and `session.json` remain
engineering proofs; see [TASKS_RUST.md](../TASKS_RUST.md).

## Mechanisms, consumers and evidence

| Mechanism / owner | Integrated consumer | Proof | Remaining restriction |
| --- | --- | --- | --- |
| [Address spaces, admission, faults](kernel/core/user_tasks/user_tasks.rs) | All separately compiled services/apps | `--smoke`: rollback, faults, stale tasks, frame/heap reclamation | One CPU (x86-64 or ARM64 proof); bounded executable catalogue and twelve-account arena |
| [Dynamic IPC and startup bundles](kernel/core/ipc/ipc.rs) | Matrix-child, root-display and physical-source connections | `--ipc-test`: moves, rejected bundles, death, quotas | Small copied messages; accepted moves can outlive their creator |
| [Backed IPC reservations](kernel/core/ipc/budget/budget.rs) | Every initial/launch account, including matrix children | Host tests fill all 32 slots; `--ipc-test` exhausts restarted creators while a sibling fills its reservation | Owned idle accounts support conserving subdivision; no sponsorship transfer |
| [CPU turns and measured ceilings](kernel/core/scheduler/README.md) | Every user launch subtree, including nested matrices | Host accounting tests; `--smoke` checks capped spinners, yields, restart debt and idle refill | Boot/owned-idle burst/refill caps; periodic-timer overrun; no deadlines, weights or service-call donation |
| [Physical-memory funding](kernel/core/user_tasks/resources/physical/README.md) | Every admitted image, stack, page table and runtime buffer; recursive matrix pool | Host conservation/bank tests; smoke rollback and retained readers; admission exhaustion and desktop pixel checks | Eager bounded bank; idle-child assignment; no swap, active rebudgeting or sponsorship transfer |
| [Recursive launch loans](kernel/core/user_tasks/lifecycle/supervision/delegation.rs) | Matrices own direct children, lend budgets further, reclaim subtrees | `--ipc-test` plus matrix replacement tests | Static launch loans plus executable-authorized process pools; fixed account arena |
| [Executable-authorized admission](kernel/core/user_tasks/admission/pool/README.md) | Apps and the matrix desktop construct descendants from code authority and a process pool; the shell admits code from sealed objects read out of the store | `--admission-test`: recursive launch, exhaustion, load rollback, retained funding, sibling survival; `--matrix-storage-test` and `desktop_test.py` admit programs from the realm | Boot catalogue or a sealed object, admitted once per reservation; twelve accounts; device grants remain static |
| [Matrix lifecycle](distribution/matrix/service/children/children.rs) | Same provider above apps and another matrix | `--matrix-test`: replacement preserves an outside sibling | Stock desktop has five direct slots; headless fixture uses two; distribution owns policy |
| [Local viewport, focus and capture](../source/platform/libraries/matrix/world/README.md) | Nested and sibling visible apps | Host policy tests; `--matrix-test`; `--matrix-desktop-test` physical focus | Four channels/groups, bounded physical keys and per-stream queues; tagged asynchronous upstream polling; owner-only registration; restricted producer service pending |
| [Owned surfaces](../source/platform/libraries/matrix/world/surfaces.omg) | App rectangles cross actual matrix boundaries to the existing compositor | Host quota/name/clipping/stacking tests; scanout removal and teardown checks | Sixteen surfaces; bounded immutable RGBX images; no text surfaces or vblank guarantees |
| [Retained compositor and hardware input](platform/services/display/compositor/compositor.rs) | Root adapter uses existing scanout/cursor and shared input decoders | `--matrix-desktop-test`; `--session-test --pressure` | Existing richer scenes/hosting remain in the earlier session fixture |
| [Private/shared page lifetime](kernel/core/user_tasks/memory/README.md) | Matrix bitmaps and existing rendering/storage labs | Host transactions; both CPU boot proofs; matrix desktop | Four shared-region slots per task, grants capped at 64 pages; sealed objects only; original sponsor retained |
| [Object storage and recovery](platform/services/storage/service.rs) | Notes and the probe desktop's colors through delegated roots | Store host tests; `objects_test.py`; `desktop_test.py`; `matrix_database_test.py` with and without faults | Two provider roots, whole-root delegation; not the production filesystem |

## Kernel boundary audit and next steps

The discoverability audit checked all 27 Rust packages and kept the
[entry routes](../wiki/architecture/discoverability.md) clear across boot, task lifetime,
CPU switches, service events, scene commits, and lab tests. Subsystem entry files live in
named files inside folders (`memory/memory.rs`) while `mod.rs` holds only Rust wiring so
the reading path survives the Omega port.

Handle locality now covers IPC, task, clock, link, and page rights (host tests verify
local names and mapping slots stay isolated from unrelated activity), though that is
narrower than whole-system noninterference:

| Surface | Current finding | Next implementation boundary |
| --- | --- | --- |
| IPC handles | [Grant table](kernel/core/ipc/grants.rs) supplies local, non-reused names | Retain this model when generalizing other capabilities |
| Task/launch/peer handles | [Caller-local names](kernel/core/names.rs); [admission reservations](kernel/core/user_tasks/lifecycle/grants.rs) and reserved fresh loan-return names | Keep this boundary when replacing fixed executable/slot admission |
| Clock and static links | [Clock](kernel/core/user_tasks/time.rs) and [link](kernel/core/ipc/link.rs) names refresh on recipient admission; unchanged peers retain their names | Separate timing authority from waiting/deadline mechanics; hardware timing remains visible |
| Page handles | [Region grants and virtual slots](kernel/core/user_tasks/memory/regions/regions.rs) are caller-local; producer-local offers require the receiving link and install a separate reader name | Ordinary IPC now copies unmapped read capabilities; writable sharing remains separate |
| IPC capacity | Backed launch-account reservations; surviving channels stay charged across creator replacement; caller-local budget query | Conserving owner/child subdivision implemented; explicit funding transfer remains; retained endpoints pin their original account |
| CPU | Measured runtime and deferred work charge persistent ancestor accounts; exhausted branches wait for refill | Qualified clocks, precise exhaustion preemption, bounded kernel work, privileged latency policy and service-call sponsorship |
| RAM | Physical reservations cover images, stacks, page tables and buffers; accepted readers retain original sponsor charges | Active pressure policy and explicit sponsorship transfer |
| Admission | Executable capabilities choose code for funded unbound accounts; recursive pools and rollback | General executable transfer/loading and larger arenas |
| Devices | Local register/IRQ grants proved by userspace COM2; restricted framebuffer/PS2/ATA adapters | Prove MMIO/interrupt grants with another device and ISA; DMA needs a separate ownership/isolation design |

Matrix input wakes idle apps, placement changes replay scenes without app repaints, and
`--matrix-desktop-test --pressure` adds a 20% nested spinner beside storage while logging
key-to-scanout latency (equal turns and remaining sync parent RPCs still need latency
work). Owned surfaces, physical funding, shared images, and root-adapter recovery are
integrated; trusted-path UI remains an owner question, and SMP, GPU, and DBFS follow
these boundaries.

Local names are scoped per caller and API namespace, not bearer secrets—the same number
can mean different rights in two processes, sending it in bytes grants nothing, counters
survive slot reuse (failed loads may burn reserved names), and local naming alone does
not hide timing, contention, or local history.

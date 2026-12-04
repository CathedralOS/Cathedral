# Executable-authorized admission

Start at [the syscall coordinator](../../syscalls/admission/admission.rs): it resolves an
owned executable or launch, checks capacity, and creates a launch reservation.
[reserve.rs](../../syscalls/admission/reserve.rs) enforces validation and commit order;
[Pool state](pool.rs) tracks process slots; [executables.rs](executables.rs) tracks
caller-local code names. Mapping and rollback stay in the
[boot-stack spawn path](../../lifecycle/lifecycle.rs).

## Authority and sequence

Profiles can define `startup.dynamic_tasks` unbound accounts owned initially by the boot
process, starting with zero page and channel allowances. `startup.executables` gives that
process code-only grants via `Executable::at` without allocating dormant process slots.
Catalogue entries and static launch templates share an 11-entry code cap; total process
accounts cap at 12. Catalogue grants carry no device or resource rights and are unbound
at boot.

1. `Launch::executable()` exports a code grant from an owned plain launch (device-granted
   launches cannot be exported). That local handle is independent, survives lending the
   launch, and disappears when its holder exits. Raw integers or catalogue indices grant
   nothing.
2. `Executable::reserve(limits, child_slots, admission_frames)` takes one backed process
   slot from the caller's pool, transfers unused page, channel, and physical budgets, and
   reserves child slots for the new process. Failure never touches a sibling's pool.
3. The returned `Launch` works like any other: get its `port()`, then call `spawn`,
   `spawn_with`, or `spawn_tree` with full startup endpoint moves, supervision, cancel,
   and rollback. A failed load keeps the funded reservation for retry or release.
4. Dynamic admission gives the child its own code grant (`Executable::at(0)`) so it can
   spawn bounded descendants from its own budgets. Clock rights derive only from the
   creator's clock grant; no device grants copy.
5. `Launch::allow_executable` stages a copy of a caller's code grant for an idle child,
   publishing fresh child-local names only after a successful load (failed loads keep
   staging for retry; lending or owner exit clears it). Dynamic children receive their
   own executable first, then staged distinct images. Running tasks never receive staged
   grants.
6. `Launch::assign_cpu` sets an owned idle child's burst/refill cap without clearing
   accounting, debt, or minting credit; ancestor caps still apply. This is subdivision,
   not priority or budget donation.
7. After collecting the child's exit outcome, `Launch::release()` returns unused capacity.
   Retained pages or moved endpoints pin the account—release returns BUSY until those
   charges clear, without unmapping or revoking holders.

`task::available_slots()` reports only the caller's unused process slots, and
`Launch::assign_slots()` lends them to an owned idle static or dynamic child. See
[resources](../../resources/README.md) for page and IPC subdivision.

The structured ownership tree remains the source of truth: creator death cancels running
descendants and returns launch grants and process capacity to the nearest surviving
ancestor with fresh names (returned reservations stay explicit until released). CPU
totals and ancestor debt persist, while new dynamic reservations subtract a private
baseline so they cannot read a prior occupant's direct CPU total.

## Bounds and remaining work

The lab still has 12 total process accounts, an increasing-index ownership DAG, and a
boot code catalogue—no filesystem loading, arbitrary ELF upload, executable IPC transfer,
SMP, or dynamic arena growth. Dynamic pools require one initial process. Admission uses a
per-attempt frame cap (1-800, covering max image, stack, and tables) with full rollback,
plus [physical reservations](../../resources/physical/README.md) for image, stack,
page-table, and runtime buffer RAM. Short `reserve` asks for 288 frames per account and
descendant; `reserve_funded` takes an explicit frame count. Device drivers keep static
exclusive admission. These syscalls are experimental, not a frozen ABI.

## Evidence

[Host tests](tests.rs) verify pool conservation, sibling isolation, ancestor return, and
local code names. The
[ordinary userspace fixture](../../../../../distribution/lab/channels/admission/admission.rs)
picks distinct executables, builds three dynamic levels, exhausts its pool, triggers load
failures, cancels subtrees while a sibling runs, rejects stale names, and checks
retained-endpoint charges before release. The matrix desktop also verifies that its
device-granted display launch cannot be exported; its root receives code grants and a
process pool, dynamically reserves children, stages code grants, configures code/channel/
descendant/CPU caps via owner-only `RUN`, returns funding on subtree replacement while
preserving an outside app, rolls back invalid image delegation, keeps nested pool
exhaustion isolated, and explicitly releases returned idle reservations.

```powershell
python tools/boot-harness-rs/run.py --admission-test --release --timeout 120
python tools/boot-harness-rs/run.py --admission-test --timeout 120
```

## Code from a sealed object

`Executable::from_object(object, role)` turns a readable sealed memory object into a
local code grant. The kernel takes its own read reference so frames stay alive and
immutable regardless of what the caller does with its handle, checking and copying the
page-aligned ELF directly page-for-page (header and all program headers must fit in page
0). One `reserve` consumes the grant and admits it once; afterward the launch holds no
code right so a dead child cannot respawn from reclaimed frames. Object code cannot be
lent via `allow_executable` or exported via `executable()`, while boot templates keep
their behavior. The kernel drops its reference on admission, idle-launch release, or
holder death, returning frames to their sponsor through ordinary boot-stack cleanup.

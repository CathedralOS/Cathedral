# Omega boot frontier

Cathedral's Omega kernel has passed the eighteen ordered boot checks and then
observed eight advancing timer wakes in ordinary code under controlled QEMU/OVMF.
It leaves firmware, retains its memory roots and installs all 33 exception/timer
entries. A separate stopped run checked eight interrupt returns, CPU state and
all retained table, stack and context guards. The
[boot qualification](../../../../wiki/boot/omega_uefi_qualification.md) records
the exact R13 image, source inputs and receiving conditions.

The tables, four interrupt stacks, context and boot roots remain retained while
Work runs. The [qualification](../../../../wiki/boot/omega_uefi_qualification.md) separates
these recorded boots from the current ordinary-build result. General scheduling,
persistent kernel address-space activation, a desktop and real-hardware support
remain unfinished.

The [hosted boot policy checks](../../../../tools/boot-harness/README.md#hosted-boot-policy-checks) run the geometry, paging and firmware-map code on Linux independently of a firmware boot.

The boot kernel uses Omega’s `allocation_bump` package for its bounded extent strategy. This requires [Omega #6945](https://github.com/CathedralOS/Omega/pull/6945).

The [storage package](../policy/storage) and [cloned table layout](../policy/x86_64-paging/table_storage.omg) own the fixed sizes, alignments and field offsets for their records. The [layout canary](../../../../tools/boot-harness/storage-layout/main.omg) checks the sizes and alignments of all eight representations through an external consumer. The boot owner defines the [access policies](memory/access) for its retained memory. The active firmware page table has a read-only external view. The cloned hardware tables and the temporary mapping each use an external read/write view.

Start at [main.omg](main.omg), the selected physical firmware arrival. It
validates the table and enters [firmware discovery](firmware/firmware.omg), then
[ownership](firmware/ownership/ownership.omg) for the final map/exit/grant
transaction. [handoff](handoff/handoff.omg) owns the copied boot record; the
[boot memory profile](memory/profile.omg) owns its admitted backing assumptions.

The semantic continuation is currently the [memory lab](lab/memory/main.omg),
not a normal task-starting kernel. Its [mapping entrance](lab/memory/mapping/mapping.omg)
descends into clone/program/activate/retire checks. The build selects that
continuation through `start`, which owns ordinary local kernel state.
The qualification records which image and dependency pins produced each timer
result, together with any remaining ordinary-build checks.
The [native-boot note](../../../../TASKS_RUST.md#native-omega-boot-qualification-after-the-structure-pass)
records the tested boot path and its limits. Older observations below retain their
original compiler and source identities.

This directory contains Cathedral's boot source and a bounded physical-entry
ladder. `build.omg` selects `CathedralBootstrap` for firmware arrival and binds
the target's semantic slot to `start(image, initial_storage)`. The entry
creates a zero-initialized local `KernelState` and explicitly lends it to
`enter(context, image, initial_storage)`.
`main.omg` validates the incoming table header and invokes the checked
sequence in `firmware/firmware.omg`. That sequence greets, discovers LoadedImage geometry, and enters
the map/exit/report implementation in `firmware/ownership/ownership.omg`. After successful
ExitBootServices it grants both retained roots, writes the final-map handoff
packet into initial storage, and calls `ProgramStorageEntry`.
The explicitly selected native provider transfers them to the exact
Build-selected `start`. Its ordinary call to `enter` checks the
local context, copies and checks
the handoff packet, records root lengths and reports arrival. It then admits vacancy for the fresh initial-storage
root, partitions 4096 bytes, splits and reunites that prefix at zero, half, and
full length, exercises resident memory on the reconstructed extent, then issues
two eight-byte children through brief mutable-tail borrows. An oversized request
must then report exhaustion without changing the tail's base, length or capacity.
Both children subsequently hold live residents at once. After extraction, the
kernel retains those two vacant children and the prefix's unused tail. It then
prepares an aligned page from the outer remainder, retaining every skipped byte,
the initialized page and the remaining tail with the context and image.

The fresh-image harness requires `Hello from Omega`, a complete `Owned N MiB`
line, `Boot map ready`, `Kernel entered`, `Memory split`, `Memory checked`, `Memory paired`,
`Page ready`, `Tables ready`, `CPU checked`, `Root located`, `Root read`,
`Tables retained`, `Mapping retired`, `Mapping checked`, `GDT checked`,
`TSS checked`, and `Segments ready`, followed by exactly
`........Timer wakes 8` on a complete line. The startup-only marker checker is
also used before Work by the separate stopped observer; normal harness smoke
acceptance requires the timer line too. The six-marker baseline reported 35 MiB in
QEMU/OVMF using Omega `9e04918b1d1`. The current source requires Omega's exact address-model
typing, representation-recast effect tracking and occurrence-local state-prefix
checking, in addition to the canonical `ProgramStorageEntryNativeProvider`,
ordinary local context in `start` and the private entry stack. The
current fresh-image result is recorded separately in [qualification.md](../../../../wiki/boot/omega_uefi_qualification.md). The memory step additionally
requires preserved result-membership contracts through provider settlement and
linear returns. The ownership report occurs only after successful ExitBootServices;
the kernel markers come from the selected continuation, not the firmware adapter.
Page preparation additionally requires exact generic case correspondence for
computed results: word and page placement outcomes coexist, and neither may
select the other's prepared case classifier.

The compiler provisions an image-backed private stack before the source adapter
allocates its frames. Its backing includes the exact call-chain demand, both
entry bridges and the target reserve. The foreign leaves retain their default
256 KiB allowance; Cathedral keeps a 64 KiB map buffer. The current receiving
contract does not assume a 128 KiB firmware stack: it admits only the incoming
return-address slot before the image-backed private stack is installed.
The active stack remains retained storage and is excluded from the image
extent supplied to `enter`.

`start` owns a zero-initialized local `KernelState` on that private
stack and passes its mutable reference explicitly to `enter`. The
installed entry contract supplies only the image and initial-storage roots;
Build selection does not allocate the context. The kernel refuses to report
entry if its entered flag or either initial root-length field is nonzero.
Context backing is included in the call-closure demand and remains inside the
retained suffix, never in either root transferred to the kernel.

The adapter now queries `ProgramImage::retained_suffix_start` and excludes the
entire suffix from its proposed image range before firmware exit. The compiler
places that boundary before private stack alignment, saved firmware state and
stack storage. The geometry checker first checks initial storage against the
complete mapped image, so excluding the tail cannot conceal an overlap. A fresh
QEMU image with this partition reaches the kernel continuation. This numeric
observation grants no memory authority: the admitted root provider establishes
the roots after the successful firmware exit, and the semantic bridge only
transfers those already-granted arguments.

The owner resolved foreign-output admission in Omega's
[provider-owned views contract](https://github.com/CathedralOS/Omega/blob/main/wiki/spec/build/foreign_storage.md#provider-owned-views-and-completion).
Admission of the complete applied contract establishes the promised reference's
backing, access and stability. No additional provider-root token is required.
The LoadedImage object is not inside the Boot Services table: the compiler must
retain its provider-invocation provenance separately from its lifetime anchors,
and enforce subsequent use and replacement. The reference-custody repair is
published in Omega `7f2341031b3`. Numeric root separation alone does not
establish backing; the firmware calls and admitted root provider retain their
separate backing and lifecycle obligations.

The intended acceptance is one freshly compiled `uefi_x86_64` image under
QEMU/OVMF: `Hello from Omega`, successful firmware exit, `Owned N MiB` over
COM1, then `Boot map ready`, `Kernel entered`, `Memory split`, `Memory checked`, `Memory paired`,
`Page ready`, `Tables ready`, `CPU checked`, `Root located`, `Root read`,
`Tables retained`, `Mapping retired`, `Mapping checked`, `GDT checked`, `TSS checked`,
and `Segments ready`, then exactly eight wake dots and `Timer wakes 8`, while
retaining image, every initial-storage descendant and accounted surviving
stack storage. `Memory checked` requires common-root reunion after all three partition sizes,
initialization/readback of 17, write/readback/extraction of 29, and return of the
original extent base and length. `Memory paired` additionally requires two live
resident allocations, distinct initial values 17 and 41, writes of 29 and 73,
reread of 29 after the second write, and extraction of both updated values.
Before placement, a request for the original capacity must return `Exhausted`
and preserve the residual base, length and count after both allocations.
A failed build or an old
`BOOTX64.EFI` cannot satisfy acceptance.

## Segment-table load and restoration

After the mapping check, the kernel calls
[`SegmentTablePreparation`](../../arch/isa/x86_64/interrupts/segments.omg).
The selected implementation owns a three-entry table and lends it to one
helper for the entire operation. That helper saves the current CPU table
pointer, loads the new table, reads the selected pointer back, and restores
and verifies the previous pointer before returning. It also checks the bytes
beside its ten-byte descriptor buffers. Only success permits `GDT checked`.
The kernel's image and memory roots remain owned across the call and in its
subsequent idle state.

The check masks ordinary interrupts and restores the previous flags after
restoring the table. Its admitted boot interval also excludes NMI,
machine-check and debug-exception delivery; masking ordinary interrupts does
not establish those premises. No segment register is reloaded, and no TSS or
interrupt table is installed by this check.

The following [task-state step](../../arch/isa/x86_64/interrupts/task_state.omg)
retains a second GDT, a typed TSS and its 104 encoded bytes, and separate
stack buffers for double fault, NMI, machine check and maskable interrupts.
It loads that GDT and calls the selected `TaskRegisterControl` implementation.
That operation verifies the actual loaded table and the supplied TSS descriptor
before loading the task register. `TSS checked` requires selector 24, the full
available-to-busy descriptor update, and unchanged neighboring guard words.

The entire owner stays borrowed inside the nonreturning kernel continuation,
alongside the existing boot roots. This step does not restore the previous task
register or release its backing. Its closed bootstrap interval excludes
asynchronous entry until the complete exception floor is installed; masking
ordinary interrupts alone does not establish that exclusion. No segment selector
is reloaded and no interrupt handler is made live by this step.


The following [selector step](../../arch/isa/x86_64/interrupts/selectors.omg)
replaces the firmware's cached code and data selections with this retained GDT.
It reloads code first, then data and stack selectors. `Segments ready` requires
CS 8, DS/ES/SS 16, null FS/GS selectors, the retained task selector 24, the full
expected GDT and unchanged guard words. The compiler operation preserves the
active FS/GS bases; a separate CPU witness checks that preservation.

A refused operation aborts this boot path while retaining its backing. A later
refusal does not undo a completed code reload. The code operation refuses enabled
CPU control-flow protection (CET) before changing selectors. The same closed
bootstrap conditions remain required until the exception floor is installed.


## Reproduce

Historical replay failure (2026-10-24): Omega `608f8f583b1` repairs the selected-map
carrier correspondence that rejected `page_tables.omg:89`'s `initialize` call.
The final optimized producer (`opt_level=1`, `nightly-2026-09-04`, SHA256
`f3473204f17767823c27ac875195dec7bbc687459af44e4506123c017490aee6`)
ran `--prepare --smoke` against Cathedral `1687e07b`. It passes that call and
stops in package candidate checking with 18 domain-evidence diagnostics:
retaining `Granted` on initial storage after `BootHandoff::publish`, forwarding
qualified variant payloads in `enter::admit_firmware_root`, and retaining
the table grant after `MappingHandoff::program`. No fresh image is produced and
QEMU is not started. Subsequent Cathedral main `4f163da2` changes the Rust
desktop and distribution UI library, not these boot sources or harness inputs.
The successful boot observations below remain historical evidence. At that
point the next repair was preservation of the exact domain evidence through
placed-content writes and nested field transport, followed by a fresh-image smoke.
The current result and pending checks are in [qualification.md](../../../../wiki/boot/omega_uefi_qualification.md). Omega's existing
`pass/layouts/extent_view_external_write` fixture independently reproduces the
lost `Granted` qualification on both the pre-repair and repaired compilers;
adding an explicit handback guarantee still fails its proof. Neither removing
the required domains nor replaying an older image satisfies acceptance.

Use an optimized current Omega checkout or pass its exact binary:

```text
python tools/boot-harness/run.py --compiler PATH_TO_OMEGA --prepare --build-only
python tools/boot-harness/run.py --compiler PATH_TO_OMEGA --smoke
```

`--prepare` invokes ordinary package review; it does not accept trust grants.
Follow the emitted review instructions before attempting the build again.
The accepted `omega.lock` is produced by successful checked review, not
hand-authored acceptance records. A different compiler identity requires ordinary
review again. The current local-source lock also identifies its checkout path;
regenerate it in the receiving checkout rather than committing this worktree's
acceptance as if it were portable.

## Boundaries and next work

`handoff/handoff.omg` preserves the exact successful final map and its runtime
descriptor stride, full image geometry and retained-suffix boundary. The
physical adapter writes this copy-only packet through an exclusive External
view of its existing initial-storage grant. The kernel opens a shared view
and copies the map into its invocation-owned `BootInformation` before that
storage is handed to the allocator. Entry still takes exactly two extents;
there is no hidden firmware parameter or extra root.

The packet checks format/version, map bounds and stride, original storage base,
image-prefix correspondence, and a byte-sum copy checksum before announcing
`Boot map ready`. Completion is published last. The checksum detects the tested
copy corruption; it is not authentication or proof of firmware truth. These
External byte transfers establish no Omega Resident, so no resident custody is
erased when the temporary packet storage is reused. The existing selected
profile supplies compatibility for this exact ConventionalMemory allocation.
Its selection is now explicit in the physical entry's service reach as well.
The span's packet capacity is checked before the irreversible firmware exit.

The retained map is prerequisite data for firmware-table admission, not that
admission itself. A numeric descriptor or CR3 value still cannot establish a
qualified table root, stable memory, or a retained reachable table closure.

The firmware-neutral [joint root geometry checker](../policy/geometry/geometry.omg)
validates nonempty, nonoverflowing, disjoint image and initial-storage ranges.
Its [host witness](../../../../tools/boot-harness/README.md#root-geometry-without-firmware)
checks numeric acceptance and rejection without firmware. The boot transaction
checks that geometry before ExitBootServices and retains it through success;
geometry does not supply backing or stack custody.

The selected `BootVacantStorageProvider` admits absence of live Omega residents
only for the reachable initial-storage transfer in this closed boot artifact.
The premise comes from the final-map ConventionalMemory selection, excluded
attributes, overlap audit and successful ExitBootServices transaction. The
provider body forwards the existing Granted claim; it does not zero memory or
invent backing. Direct calls cannot introduce Vacant. Its signature does not
enforce the boot-only premise: selecting it is not permission to reclassify an
image range or an occupied allocation, and future call sites need fresh review.

`split_vacant_extent` then conserves Granted and Vacant independently. The kernel
checks the returned 4096-byte prefix and remaining length before printing
`Memory split`, and retains both pieces. It neither discards the unused tail nor
claims that vacancy makes bytes readable. The selected `BootMemoryProfileProvider`
supplies the explicitly admitted Stable read/write premise for this retained
ConventionalMemory range. Its complete profile is bound to the unchanged extent;
an independently constructed profile is not authority.

`lab/memory/lifecycle.omg` first reconstructs the prefix from each partition's
complete live descendants. Its ordinary checked contract conserves Granted and
Vacant separately; numeric equality supplies neither backing nor a fresh grant.
The zero/full cases retain empty children as distinct claims. This requires
Omega's local common-root content-reunion support, including composition through
completed helper calls. It is not independent-root merging or allocation release.

It then initializes one `KernelWord` with 17, lends a mutable
resident view through a helper, writes and reads 29, ends that loan, and extracts
29. The kernel checks those observations and the original returned extent before
printing `Memory checked`. The rest of the split allocation remains owned. This
is real access to retained firmware memory, not a snapshot restored by the
interpreter. It does not establish a general allocator or independently verify
the provider's memory-mapping premise.

The subsequent `exercise_pair` calls the ordinary `alloc::bump` package twice,
borrowing its `Bump` strategy only for each allocation. It preserves Granted and
Vacant separately, restores the tail and remaining count, and returns an owned child.
It then calls `try_allocate` for the original capacity, sixteen bytes more than
the residual. The boot observes `Exhausted` and unchanged tail base, length and
capacity; these observations grant no custody or static allocation premise.
The result stays owned even if the allocator unexpectedly returns another
extent, so the failed oracle cannot hide dropped custody.
Both eight-byte children are then initialized together, mutated and extracted.
Reading the first again after writing the second checks their runtime separation.
Every rejected initialization path retains the vacant storage and extracts any
resident already established; it cannot announce success. No failure path
discards the unused tail.

A zero-byte request is a discriminating control: it succeeds without changing
tail geometry, but must suppress `Memory paired` because it is not exhaustion.
That freshly compiled control reaches `Memory checked` and then fails the smoke
oracle. This distinguishes the result-tag check from the numeric comparisons.

This is a bounded physical witness of `alloc::bump` allocation, not its complete
retirement/reset lifecycle. It deliberately retains all returned children
instead of merging unrelated formal claims. Omega's open Q1 governs that modular
lineage contract; it does not prevent allocation or simultaneous live residents.

## Aligned page preparation

`lab/memory/page.omg` reserves one aligned 4096-byte page after an ordinary eight-byte
leading reservation. The resulting misalignment exercises retained padding,
rather than relying only on firmware-aligned input. Address-to-count conversion
uses the explicit 64-bit address-model premise already supplied by this UEFI
target; it does not assume that every Omega target has 64-bit addresses.

The page is one `KernelPage` containing 512 words, not 512 separately authorized
fields. Checked vacant splits preserve the leading reservation, padding, page
and tail. Native placement initializes the first and last words to 17 and 73.
Indexed resident access through helper calls reads those words, writes 29 and
97, and rereads both. It then extracts the whole value and independently checks
the updated words and untouched interior, initializes a zero page,
extracts and checks all 512 zeros, then reinstalls and retains that exact image.
Every rejected placement retains its returned vacant extent. The success marker
requires the aligned base, exact page length and both content checks.

One Stable read/write field permission covers the page array. Each bounded
index derives a scalar accessor from that same live resident occurrence; the
array is not expanded into 512 permissions. Whole-value initialization and
extraction retain their separate custody transitions.
Changing only the expected extracted final word from 97 to 98 still boots through
`Memory paired`, but suppresses `Page ready` and fails the fresh-image smoke.
The harness also rejects missing, partial, forged-prefix and out-of-order page
markers. These observations do not establish page-table installation or validate
the provider's external backing premise independently.

## Retained inactive page tables

After `Page ready`, the kernel passes the remaining vacant tail to the
x86-64 [page-table builder](lab/memory/inactive_builder.omg) and lends the existing resident
page as the target. Four consecutive aligned pages hold PML4, PDPT, PD and PT
words. Four Stable array permissions cover their 2048 slots; the builder uses
the shared hardware-facts codec rather than relying on ordinary record layout.

The selected leaf is RW, supervisor-only and NX; links are present and writable.
The builder reads all four selected words from resident RAM, checks their exact
encoding and link/endpoint consistency, then scans every other slot for zero.
Only that complete readback permits `Tables ready`. Every outcome retains the
target, alignment padding, table reservation and remaining storage.

A fresh QEMU/OVMF image reaches all eight markers and reports 35 MiB.
Changing only the first link from the PDPT page to the PD page still reaches
`Page ready`, but suppresses `Tables ready` and fails the smoke oracle. This
checks the resident link readback, not merely source-level codec arithmetic.
Compilation needs Omega's declaration-preserving reference-call proof repair
and occurrence-local cleanup case evidence: a rejected nested reservation
must retain its storage even when earlier partial transfers retire live facts.

## Borrowed page snapshot

`lab/memory/mapping/firmware/root.omg` copies a qualified 4096-byte page through a read-only
External placed view. It retains the view through the copying states and
returns an ordinary 512-word snapshot; the caller keeps the original extent.
`prepare` in the [page lab](lab/memory/page.omg) exercises it on the known resident page before extraction,
checking 29 and 97 at its endpoints and zero in every interior slot. Only a
valid snapshot permits `Page ready`. A fresh QEMU image with the snapshot
oracle changed to require 98 stops after `Memory paired`.

The view needs Omega's borrowed nonresident placement operation and preservation
of its result lifetime and exact backing through local storage, case selection,
state parameters and indexed reads. It creates no Granted, Vacant or Resident
qualification. The selected provider still supplies the exact range's profile.
External observation is deliberate: hardware may change accessed bits in active
firmware tables, so Stable observation would be an unsupported promise.

The known-page test also requests a Stable view through the External-only
`FirmwareMemory` supply role. It must return `IncompatibleSupply` even though
`BootMemory` supplies stronger permissions for that same backing. Both roles
are explicit applied boundary requirements; choosing a role does not grant
storage or borrow permissions. The ordinary RAM provider lives in
`memory/profile.omg`; the firmware provider lives beside the snapshot operation.
Snapshot success does not install translations.

## CPU paging profile

After table readback, `Kernel::observe_paging` reads CR0, CR4 and IA32_EFER through
checked assembly. The pure `core::paging_profile` policy requires protected mode,
paging, write protection, PAE, active/enabled long mode and NX. It excludes
five-level paging, global pages and PCID: those need different table or
invalidation protocols. Only an accepted observation permits `CPU checked`.
The native QEMU/OVMF boot reaches this marker; the hosted policy witness checks
every required bit, every excluded bit, and unrelated-bit tolerance through both
execution engines. The privileged observer remains in the boot composition so
ordinary clients can use the pure policy without machine-owner authority.

This is a CPU observation, not a persistent regime claim or mapping permission.
Activation must recheck under its held authority and preserve the regime through
the transition. No control register is written by this milestone. Omega needs
catalogued control-register events retained through executable lowering; merely
recognizing their assembly spelling or accepting source is insufficient.

## Active firmware-root location

After the CPU checks, `Kernel::locate_firmware_root` reads CR3 and calls
`memory_map::firmware_root::FirmwareRootMap`. The checker uses the retained
final map's actual descriptor stride, scans the complete map, and requires one
descriptor to cover the complete aligned root page. It rejects duplicate or
partial coverage, malformed geometry, reserved attributes, runtime/removable/
special-purpose backing, and ownership outside the selected post-exit
LoaderData/BootServicesCode/BootServicesData policy.

The complete mapped image, including the retained private-stack suffix, and
the original initial-storage allocation are exclusions. Checking only the
current residual tails would miss memory already partitioned into children.
Only successful numeric location permits `Root located`; the root address
is retained in the invocation-owned kernel context.

The pure descriptor vocabulary lives in `contracts/uefi/memory`, separately
from callable Boot Services. This lets the same map checker run after exit
and in the hosted [policy witness](../../../../tools/boot-harness/README.md#firmware-root-map-policy)
without inventing hosted firmware providers.

Numeric location itself is not an admitted Extent or a table read. After that
check, the selected root provider admits exactly the aligned 4096-byte root
range. This third root is acquired inside the kernel; the physical handoff
still transfers exactly two roots. Admission asserts readable physical backing
and a live identity mapping after firmware exit, retained throughout the idle
kernel's lifetime. The map scan and numeric exclusions do not prove those
external premises. No firmware call, allocator reuse or remap may revoke them.

`FirmwareMemorySupply` provides only External full-width 64-bit reads, with
hostile peer writability, no Stable permission and no CPU write permission.
`PagingHandoff::snapshot<FirmwareMemory>` copies all 512 entries from the
admitted root; `Root read` requires a successful copy with at least one present
entry. The original grant is retained on every subsequent success and failure
path. The root is not reclassified as Vacant or an Omega Resident. Hardware
may update entries during the copy: it is not an atomic hierarchy snapshot.

`lab/memory/mapping/firmware/firmware.omg` continues from that root into a bounded four-level
traversal. Every new child must pass the same complete-map and full image/
original allocator-root exclusions before its separately admitted grant.
Physical frames are deduplicated; the same frame may be visited once at each
translation level without acquiring duplicate authority. Large 1-GiB/2-MiB
leaves end descent, while PT bit 7 remains PAT, not a child-table selector.
The numeric classifier's hosted witness is
[`tools/boot-harness/table-walk`](../../../../tools/boot-harness/table-walk/main.omg).
It establishes no physical access permission.

The inventory retains at most 2048 distinct table frames and 8192 frame/level
work items. Exhaustion, invalid topology, failed eligibility or unavailable
External observation returns an incomplete inventory; success and failure
retain every acquired root. `Tables retained` requires complete traversal,
not merely reading the root or filling the budget. The external admission
extends readable, identity-mapped backing to these exact reached pages and
requires quiescent table topology during this closed boot; hardware A/D writes
remain permitted. Numeric bytes do not prove those premises. This bounded
inventory is not a general allocator or a mapping-equivalence proof.
The QEMU/OVMF boot used here has 1028 reachable frames, so the former 256-frame
budget could not complete it. A fresh image built with the compiler's
conditional-custody and bounded membership-selection repairs
reached all thirteen serial milestones through `Tables retained`; the otherwise
identical control limiting queue admission to one item reached `Root read` but
did not emit `Tables retained`. Both images were freshly compiled and booted.
The positive build and thirty-second smoke took 554.47 seconds, with 10.93 GB
maximum resident memory; this is a development-workflow cost, not guest boot time.
The fresh-allocation StableRW profile is not authority over arbitrary firmware
addresses.

## Closed mapping activation and retirement

After table retention, `lab/memory/mapping/custody.omg` snapshots the firmware path to the
reserved virtual range and `arch::isa::x86_64::memory::clone::X86PageTableClone` copies only that path into
the four owned table pages. Off-path translations remain intact, including
image and private-stack mappings. Splitting large leaves preserves their PAT
encoding. Making a selected parent writable first pushes its previous read-only
ceiling into every copied child; supervisor/user and NX ceilings stay on the
new pointer. Hosted native/Terminal controls exercise these numeric rules.

The root grant beside `Kernel::mapping` explicitly admits a fresh 12-KiB
virtual-space claim at 1 GiB; it is not a physical-memory grant inferred from an
address. `BootVirtualReservation` qualifies that already granted claim.
`lab/memory/mapping/region.omg` initializes a distinct three-page physical allocation
from the retained vacant tail before any alias exists. The original one-page
construction witness, new physical region, replacement tables and inventory stay
independently owned. Neither numeric layout nor a copied table word grants
backing, freshness or authority.

Before hardware use, the Stable table-construction loan ends and the table
resident is extracted. Hardware then accesses the table allocation through
the admitted External-only table role, permitting accessed/dirty writes without
pretending those bytes are an immutable Omega resident. The selected closed
provider additionally admits effective write-back cache compatibility, including
the physical identity aliases and MTRR/platform effects. A PAT[0] check alone
does not establish that premise.

`lab/memory/mapping/activation.omg` exclusively borrows the whole `BootMapping` carrier,
disables interrupts and rechecks the live CR0/CR3/CR4/EFER/PAT profile immediately
before installation. The supported uniprocessor regime excludes PGE, PCID,
five-level paging, CET and PKS. MOV CR3 publishes the new root and flushes its
non-global translations. A temporary External view checks zero endpoints on
each mapped page, writes the distinct pairs (73,97), (74,98) and (75,99), and
reads them back. That view ends before
restoring the exact original CR3 and checking it again. No physical Stable view
is live across the alias or activation window.

Only a returned, retired transaction and an independent root observation permit
`Mapping retired`. Physical resident readback after restoration must then find
each page's own endpoint pair before `Mapping checked`. A failed probe must still retire; it cannot
announce mapped success. All storage descendants and the firmware hierarchy
remain retained on every normal return. An unrecoverable activation failure
aborts without returning storage for reuse.

The shared numeric cloner installs any contiguous range of 1–512 pages that
fits the selected leaf-table suffix, rather than having a separate path for
each count. It refuses cross-table requests or physical-frame exhaustion;
late refusal discards only candidate bytes, never the borrowed old snapshot.
This boot composition selects three pages and retains every split descendant
on allocation, clone and programming refusal. The scope remains one synchronous
uniprocessor transaction, not a general escaping address-space API, demand-grown
cross-table mapping, remote shootdown, independent backing proof or enabled
interrupts. Guest boot time and compiler build time are separate measurements.
Use an Omega compiler containing `8d202634513c` or later for checked CLI/STI
native realization; source recognition alone did not support this activation.

After these mapping checks, the kernel retains its context, image and storage
children through the installed exception floor and timer Work loop. The current
controlled qualification observes eight advancing wakes and repeated interrupt
returns; it does not provide a general kernel heap or scheduler. This
nonreturning boot does not exercise normal-return cleanup or a returning
application's allocation release protocol.

`Main::run` remains ordinary checked logic, not an implicitly installed raw ABI.
PE subsystem selection, a same-shaped pointer, or an empty root-provider body
is not proof of firmware validity or authority. The selected provider's admitted
contract and the successful final-map/ExitBootServices transaction remain part
of the boot's trusted boundary; the serial marker does not independently prove
firmware correctness or every backing assertion.

The `std` and `alloc` dependencies select the same immutable Omega workspace
revision in [build.omg](build.omg). The former supplies the
firmware calling vocabulary; the latter exports the borrowed `Bump` API.
One workspace lineage cannot resolve to conflicting source roots. These pins
supply library source, not a compiler binary, and require no sibling checkout.
Use a compiler containing the checking repairs described above and separate
repository-metadata acquisition limits: this pinned repository exceeds 65,536
entries although the selected std source does not. Selected-package source and
cache custody limits remain unchanged. The six-marker boot above was an earlier
milestone; the earlier mapping image reached all fifteen markers after ordinary
review. The timer result above used its frozen matching library; the qualification
records the status and identities of later ordinary Git-pin builds.

The local calling policy deliberately remains a normal named implementation;
it must not collide with std's same-spelled policy. Firmware layouts and OS
map-selection/retry policy stay in authored Omega, not compiler intrinsics.

Firmware calls use static boundary requirements with explicitly selected named
providers. `Main` stores only invocation data; the console/table borrows, image
handle and map key remain ordinary arguments. There are no `Binding` fields or
implicit provider arguments. Selecting the implementations does not establish
the validity or lifetime of those firmware values.

The smoke harness checks greeting, firmware exit, ownership reporting,
arrival in the selected kernel continuation, real-root partition and coexisting
resident read/write/extraction. It is a bounded boot witness, not
a working operating-system claim; the Rust bring-up lab is separate evidence.

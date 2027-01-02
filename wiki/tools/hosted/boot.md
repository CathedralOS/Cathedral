# Cathedral Omega boot harness

[Tools](../index.md) · [Source](../../../tools/hosted/boot/)

This host-only tool compiles the Omega boot source and boots that invocation's
image under QEMU/OVMF. Smoke acceptance requires all twenty-four ordered boot
markers, then exactly eight wake dots and the complete `Timer wakes 8` line. See the [boot frontier](../../architecture/kernel/boot.md#boot-and-handoff)
for the required compiler support and remaining kernel work. The Rust lab has its
own harness and is not evidence that the Omega source works. The
[current qualification](../../boot/omega_uefi_qualification.md) records
the observed boot results, failure controls, and remaining limits.

## Firmware physical entry

On an OVMF/QEMU x86-64 setup, build and run the pure-Omega [harness-cli](../../../tools/hosted/boot/harness-cli/build.omg)
against the small firmware-return fixture:

```sh
"$OMEGA_BIN" build --target linux_x86_64 --build-dir build/host/boot-harness-cli tools/hosted/boot/harness-cli/build.omg
./build/host/boot-harness-cli/cathedral_boot_harness_cli --run "$(pwd)" "$OMEGA_BIN" arrival 30000 build/boot-harness/arrival "$(command -v qemu-system-x86_64)" "${OVMF:--}" "${OMEGA_LIBRARY_ROOT:--}"
```

Set `OVMF` to the firmware image when it lives outside the standard search
paths. Set `OMEGA_LIBRARY_ROOT` to the matching library directory for a
development compiler.

This builds a fresh EFI application bound directly to `uefi_x86_64::PhysicalEntry`.
The entry point receives `EfiBootSession in Active` and `@EfiSystemTable in FirmwareArrival`,
checks the System Table header, its CRC, and the presence of Boot Services and console output,
and consumes the session through `return_to_firmware` into `EfiReturn in PreExitReturn`.
It returns `EFI_NOT_READY` after those checks pass, or `EFI_INVALID_PARAMETER` if a check fails.
The harness observes the status that OVMF reports for the booted QEMU disk. This exercises
direct freestanding physical arrival and return without granting storage, invoking firmware
table calls, or installing interrupts. The kernel smoke still requires all kernel markers and
eight timer wakes.

## Comparing firmware runs

For [independent firmware qualification](../../spec/boot/uefi_entry_handoff.md#qemu-q35-reset-authority),
pair OVMF with Omega firmware that starts at q35 reset. Record which image
ran at reset for each boot. Label any Omega provider started by OVMF or
another board initializer as a staged test, even when both logs pass.

Compile once and copy that image to `esp/EFI/BOOT/BOOTX64.EFI` under each of
two fresh run directories. Use `--boot smoke 30000 <run-dir> <qemu> <fw-code> <fw-vars|->`
for each compatible firmware. Keep separate writable state. Preserve the ESP,
`serial.log`, firmware identity, initial variables, QEMU arguments and platform
assumptions for each boot. Run the comparison on those saved directories.

```sh
./build/host/boot-harness-cli/cathedral_boot_harness_cli --check-smoke-pair build/boot-harness/ovmf build/boot-harness/authored
```

The command rejects identical joined image paths, checks the MZ prefix and
compares all staged bytes through EOF in 16 KiB chunks. It applies the same
`--check-smoke` gate to each log independently. It cannot detect path aliases,
validate a complete PE file or establish which firmware and image produced a
log. The runner must retain that evidence.

Two direct QEMU 10.0.13 q35/TCG runs with OVMF 2025.02 and fresh variable
copies passed using the same 5,205,504-byte Cathedral EFI image (SHA-256
`5f24e2a5e8e44fa69acf717b14b6009a2fb10bb5cd7e481949c24585beb5e05e`).
Both CLI builds (Omega `51901d1fca68` and `7c4e09cba19`) rejected a missing
image, truncation, a difference at offset 16384 and seven wakes in either
log. These are OVMF controls. The Omega firmware boot is still pending.

## Run

Build and run the standalone pure-Omega [harness-cli](../../../tools/hosted/boot/harness-cli/build.omg) directly (no Python required):

```sh
"$OMEGA_BIN" build --target linux_x86_64 --build-dir build/host/boot-harness-cli tools/hosted/boot/harness-cli/build.omg
./build/host/boot-harness-cli/cathedral_boot_harness_cli --self-test
./build/host/boot-harness-cli/cathedral_boot_harness_cli --run "$(pwd)" "$OMEGA_BIN" build-only 30000 build/boot-harness/run - -
./build/host/boot-harness-cli/cathedral_boot_harness_cli --run "$(pwd)" "$OMEGA_BIN" smoke 30000 build/boot-harness/smoke qemu-system-x86_64 -
```

The timer installation requires two explicitly reviewed platform conditions.
Pass their exact records with `--bootstrap-assumptions FILE` and
`--interrupt-delivery-assumptions FILE`, or set `OMEGA_BOOTSTRAP_ASSUMPTIONS`
and `OMEGA_INTERRUPT_DELIVERY_ASSUMPTIONS` for F5. The harness forwards them
only to compilation. Omega checks their program, target, entry and installation;
records from another compilation cannot authorize this one. Selecting QEMU
does not create either condition or establish loaded-memory permission. The
qualification records the conditions used for the controlled boot.

Compiler selection is explicit `--compiler` / `OMEGA_BIN`, then a checkout
at `--omega-repo` / `OMEGA_REPO` (default sibling `../Omega`), then an
installed `omega`. The checkout route runs `mbx run --locked -p omega` and requires
[Mr Boxington](https://github.com/jdx/mr-boxington), Omega's build manager, on
PATH. It runs from the Omega checkout so Rustup selects that checkout's pinned
toolchain and Cargo reads its local configuration. An explicit optimized binary is preferable for
repeated iterations. In isolated worktrees, supply the checkout or binary
explicitly.

The distribution's `source/distribution/profile.json` selects the entry and
`uefi_x86_64` target. Each compilation uses an empty temporary output
directory. Only the newly emitted `cathedral.exe` or `cathedral_firmware_arrival.exe` is copied to
`build/boot-harness/run-*/esp/EFI/BOOT/BOOTX64.EFI`; failed compilation or success
without an image stops before QEMU. An old ESP image is never a fallback.

## Firmware and execution

Install `qemu-system-x86_64` on PATH. Windows also checks the standard
`C:/Program Files/qemu` installation. Firmware lookup accepts `OVMF` as an
explicit combined image, then checks QEMU's bundled split firmware (including
Homebrew), Linux OVMF/edk2 paths and the local reference checkout. Missing
firmware is an error. Split firmware gets a fresh writable variable store.

Without `--smoke`, QEMU's serial console is interactive. With it, the guest
runs headlessly for at most `--timeout` seconds (default 30), and this run's
serial log must contain the greeting followed by a complete numeric
`Owned N MiB` line, then `Boot map ready`, `Kernel entered`, `GOP ready`, `Frames ready`, `Image ready`, `Policy ready`, `Memory split`, `Memory checked`,
`Memory paired`, `Page ready`, `Tables ready`, `CPU checked`, `Root located`, `Root read`,
`Tables retained`, `Mapping retired`, `Mapping checked`, `W^X active`, `GDT checked`, `TSS checked`,
`Segments ready`, and `FX ready`, followed by exactly `........Timer wakes 8` on a complete
line. Missing or partial dots, a different count or a wake report before the
startup markers fails. `Timer failed` also refuses the run.

The GDT marker requires the kernel to load its own temporary segment table,
read back its pointer and limit, and restore the previous table before returning.
It also checks neighboring buffer bytes. The table stays borrowed throughout
the operation, and the existing memory roots remain owned. This check does not
reload segment registers or install the task-state and interrupt tables needed
for timer delivery. Its closed boot interval excludes NMI, machine-check and
debug-exception delivery; masking ordinary interrupts alone does not establish
those assumptions.
The TSS marker additionally requires activation of the kernel's retained
interrupt-stack table, selector readback, the complete descriptor busy-bit
update, and unchanged neighboring guards. Its 7-entry GDT (including Ring-3
code `0x2b` and data `0x33` descriptors), encoded task state and four
stack buffers stay borrowed with the boot roots in the idle continuation.
The selector marker then requires CS 8, DS/ES/SS 16, null FS/GS selectors,
task selector 24, the complete expected 7-entry GDT and unchanged guards. Code
reload precedes data reload; a refusal aborts the boot while retaining all
backing. The checked operation preserves active FS/GS bases, as verified
separately by Omega's CPU witness. The table and boot roots remain alive after
the marker. The FX marker then requires a live `fxsave64`/`fxrstor64`
round-trip over 16-byte-aligned 512-byte `LayoutStorage` with non-zero x87 FCW /
SSE MXCSR bytes.
After `FX ready`, the selected installer publishes all 33 entries: the
32-vector fatal exception floor and one returning timer handler. Work prepares
the PIC/PIT, claims separately advancing wake timestamps and emits one dot per
ordinary-code wake before the eight-wake report. Code, table, task state, all
four stacks, context and boot roots remain retained. The controlled R13
qualification also checked eight returns and all guards with a separate frozen
observer; this normal serial harness does not perform those debugger checks.
The exact pinned configuration and two reviewed bootstrap/delivery conditions
are in the qualification record. The final build from reviewed Git dependencies
reproduces the qualified image byte for byte and passes fresh undisturbed and
observed boots. The milestone does not establish a scheduler, fatal-delivery execution,
SMP support or real hardware.
The boot-map marker requires the kernel to copy the final memory map from the
explicit initial-storage packet and check its format, byte count, descriptor
stride, checksum, original storage base and image-prefix correspondence. It
does not authenticate firmware or grant table-root authority. The partition marker
requires the kernel to establish vacancy for its initial-storage root, split
4096 bytes with the checked core operation, and observe both returned lengths.
Both children remain owned. `Memory checked` additionally requires successful
resident initialization with 17, readback of 17, mutation and readback of 29,
extraction of 29, and return of the original extent base and length.
`Memory paired` requires two owned eight-byte allocations from the checked
`alloc::bump` package through brief strategy borrows, rejection of an oversized
request with unchanged tail base, length and capacity, two simultaneous residents
initialized with 17 and 41, independent
writes of 29 and 73, rereading the first after the second write, and extraction
of both updated values. `Page ready` additionally requires an aligned 4096-byte
page prepared after an eight-byte reservation, indexed resident reads of 17 and
73, helper writes of 29 and 97 to the first and last words, rereads, a borrowed
External snapshot of all 512 words, and independent whole-page extraction of
those updated values,
zero readback of all 512 words, and retention of the initialized page, padding
and remaining tail. Changing the expected extracted last word from 97 to 98
suppresses the page marker while the preceding markers still appear. Requiring
98 instead of 97 in `PageFrame::check_snapshot` also suppresses that marker:
the snapshot's copied bytes participate in acceptance. The snapshot borrows
the original grant without moving resident custody or claiming Stable access.
On that same known backing, an External-only supply role must refuse Stable
view formation despite the stronger ordinary-RAM role also being selected.
This refusal is another prerequisite for `Page ready`.
`Tables ready` additionally requires four aligned, resident 4096-byte table
pages carved from the retained tail. The kernel writes the three links and one
RW/supervisor/NX leaf to the retained target page, reads the actual packed words
back, validates their complete fields and walk endpoints, and reads every unused
slot as zero. Padding, target, tables and remaining tail stay owned. This is
inactive hierarchy construction, not a CR3 switch or a successful virtual access.
`CPU checked` requires the supported four-level paging regime. `Root located`
requires the actual CR3 frame to pass the full final-map eligibility scan and
complete image/private-stack and original allocator-root exclusions. It grants
no table access and does not retain the reachable firmware-table closure.
The subsequent `Root read` requires an explicitly admitted root extent,
an External-only profile and an actual 512-entry snapshot containing a present
entry. The grant remains retained. This tests root observation, not full
reachable-table retention or activation; the backing and identity-mapping
premises remain explicit external admissions.
`Tables retained` additionally requires completing the reachable four-level
table inventory: every distinct frame has one retained grant, every frame/level
pair is visited once, every new child passes final-map/exclusion checks, and
large leaves end traversal. The 2048-frame/8192-item budgets must not be exhausted.
Every failure retains the incomplete inventory without emitting that marker.
The backing, identity mapping and quiescent-topology premises are explicit
boundary admissions, not facts established by descriptor bytes. This marker
does not mean the replacement hierarchy is active.
`Mapping retired` follows a closed temporary CR3 installation, mapped-region probe
and exact restoration, with an independent root readback by the caller.
`Mapping checked` additionally requires successful mapped writes of distinct
endpoint pairs (73,97), (74,98) and (75,99) across three contiguous pages,
followed by every page's physical resident readback after retirement.
Firmware translations and every
storage descendant remain retained. The live CPU profile is rechecked with
interrupts disabled. This is a synchronous uniprocessor region transaction
within one leaf table, not an escaping mapping API or remote-TLB completion
protocol. Virtual-namespace issuance,
effective cache compatibility and backing remain explicit provider admissions.
All storage descendants remain retained. A split-only, single-resident,
paired-allocation, page-only or selector-only boot does not satisfy this
acceptance. Missing, truncated or out-of-order markers fail.
Timeout alone is not success. The check observes those
milestones; it does not prove firmware correctness or long-term liveness.
The serial oracle observes the kernel's checks; it does not independently grant
Stable access, prove compiler correctness, or demonstrate a general allocator.
The exhaustion result remains owned through the retained kernel state. Replacing
only the oversized request with zero bytes creates a success result with unchanged
geometry; the final marker must disappear. This is a source-level boot control,
not an alternative harness success condition.

Logs, firmware copies and the ESP stay in a unique retained `run-*` directory
under `--build-dir` (default `build/boot-harness`). Concurrent invocations never
share images or logs. No network device is attached and reboot is disabled.

Host-only milestone and parser self-test:

```sh
./build/host/boot-harness-cli/cathedral_boot_harness_cli --self-test
```

## Hosted boot policy checks

From the Cathedral root, build and run the pure-Omega [harness-cli](../../../tools/hosted/boot/harness-cli/build.omg)
against the eight hosted fixtures:

```sh
"$OMEGA_BIN" build --target linux_x86_64 --build-dir build/host/boot-harness-cli tools/hosted/boot/harness-cli/build.omg
./build/host/boot-harness-cli/cathedral_boot_harness_cli --run-policies "$OMEGA_BIN" "$(pwd)" linux_x86_64 build/boot-policy
```

The runner updates each fixture's local package lock, interprets the selected
application in Psi, builds it from the same `build.omg`, and runs the fresh native
executable. Complete any requested package review and rerun the command.
Omega revision `115110a7f27762f672e95686aca36d03cfb464f6` was tested on
Linux x86-64. The separate QEMU smoke test above exercises firmware handoff,
interrupt delivery and timer wakes.

The storage-layout fixture checks the size and alignment of the kernel word, kernel page,
firmware root, mapping and mapped regions, boot handoff, hardware table and inactive
table carriers. It uses the same type declarations as the boot package.

The paging-profile fixture checks CR0, CR4 and EFER against the bootstrap
requirements and exercises each excluded mode. The other fixtures are detailed
below.

## Root geometry without firmware

`root-geometry/main.omg` runs the kernel's geometry checker on twelve
cases: both range orders, adjacency in both orders, overlap, containment,
identical ranges, either empty root, either overflowing endpoint, and the
largest accepted one-past endpoint. A wrong result crashes; success exits 0.
Eight additional cases exercise `exclude_image_suffix`: valid interior cuts,
either storage ordering, boundaries outside the image or leaving an empty
residual, and initial storage overlapping the retained tail. All twenty cases
must succeed in both native and Psi execution.

The native and Psi runs validate numeric geometry. The helper grants no storage,
performs no firmware calls, and cannot establish stack survival or successful
UEFI handoff. The boot transaction separately invokes this checker before exit.

## Firmware-root map policy

`firmware-root/main.omg` runs the same firmware-root checker used after
the CPU observation. It covers a valid root in an unsorted runtime-stride map,
CR3 flags/reserved bits, malformed map and descriptor sizes, missing/duplicate
coverage, image/storage exclusions, disallowed ownership and attributes, and
page-count/end overflow. An incorrect decision crashes; success exits 0.
The scan carries its validated map/stride bounds through every loop state and
uses Exact arithmetic. An arbitrary-input caller in the harness forbids Trap
independently of the assertion helper, matching the kernel's crash restriction.

Both engines must exit 0. These synthetic bytes establish numeric policy
behavior, never physical backing or access authority. The firmware smoke test
separately observes the real CR3 and retained final map. Neither test establishes
successful mapping installation.

## Firmware table-entry policy

`table-walk/main.omg` checks the kernel's four-level entry classifier on sixteen
numeric cases, including absent entries, child links, both large-page sizes,
large-page PAT, reserved alignment bits, PT PAT and invalid levels.

Both engines must exit 0. These decisions grant no backing or table authority;
the UEFI boot separately acquires and retains each reached physical frame.

## Path-copy policy and retirement control

`table-clone/main.omg` exercises the actual kernel paging policy’s `prepare_range` operation:
absent paths, 4-KiB/2-MiB/1-GiB paths, large-leaf PAT conversion, read-only
parent ceilings, NX and supervisor/user preservation, unchanged off-path words,
and malformed geometry or supplied-child links. The shared range operation also
checks every output leaf of a three-page request, a complete 512-page table,
the final table suffix and final representable physical frame. Zero, unaligned,
oversized, cross-table and physical-frame-overflow requests refuse without
changing the borrowed snapshot. This is numeric policy, not a
root grant or hardware activation.

Both engines must exit 0. For the source-level retirement control, copy the
authored source tree to an isolated scratch project, change only the final
mapped-probe expectation in
`source/kernel/boot/uefi/lab/memory/mapping/activation.omg` from
`last == 97 + next` to `last == 97 + next + next / 2`, complete ordinary package
review, then build and boot a fresh image. For the configured three pages,
the first two expectations stay 97 and 98; only the last changes from 99 to
100. The writes and retirement code stay unchanged. The guest must reach
`Mapping retired` but never `Mapping checked`; the normal smoke oracle must
reject that stream for the missing mapped-write/physical-readback marker.
An old image, an early boot failure or a timeout without retirement does not
satisfy this control. Do not change the production source to keep the negative
expectation, or weaken the smoke oracle to accept it as a successful boot.

## Boot storage projections

The handoff fixture writes and reads both ends of the nine-word header and the 65,536-byte payload. The inactive-table fixture does the same for each of four 512-entry pages. Both use fresh local storage with the kernel’s fixed-layout declarations. Their results cover field projection in the compiled representation. Firmware memory ownership and page-table activation require the separate boot checks.

# Compiler and hosted checks

[Tools](../index.md) · [Projects](../../../tools/checks/) · [Command registry](../../../tools/boot/harness/projects/canary.omg)

Use the [built harness](../index.md#start-a-run) from the repository root.
A canary is a small project that exercises a particular contract. Each
name below links to the build plan the harness selects.

```sh
"$h" --canary-check "$PWD" "$OMEGA_BIN" extent-root-canary "${OMEGA_LIB:--}"
"$h" --canary-run "$PWD" "$OMEGA_BIN" linux_x86_64 extent-root-canary "${OMEGA_LIB:--}"
"$h" --canary-check "$PWD" "$OMEGA_BIN" uefi-root-canary "${OMEGA_LIB:--}"
"$h" --canary-run "$PWD" "$OMEGA_BIN" linux_x86_64 timer-root-work-canary "${OMEGA_LIB:--}"
```

`--canary-check` asks the compiler to check the project. For provider changes, use
`kernel-arch` or `hardware-facts` to check the entire owning package. Use `--canary-run` for
root, timer wake, UEFI calling policy and [packed page-table](#packed-page-table-fields) assertions.
A successful compile alone cannot establish port traffic, firmware
behavior or interrupt delivery.

| Name | Subject | Mode |
| --- | --- | --- |
| [`kernel-arch`](../../../source/kernel/arch/build.omg) | PIC, PIT, APIC, interrupt and paging providers | Check |
| [`hardware-facts`](../../../source/platform/drivers/facts/build.omg) | Hardware data and layout policies | Check |
| [`uart-16550-facts-canary`](../../../tools/checks/devices/uart-16550-facts/build.omg) | COM1, register offsets, DLAB aliases and control bits | Check |
| [`extent-root-canary`](../../../tools/checks/memory/extent-root/build.omg) | Image and storage permits, five expected compiler rejections, stack-backed word and aligned page residents, reassembly and allocator exhaustion | Check and run |
| [`uefi-root-canary`](../../../source/kernel/boot/uefi/firmware/post_exit/build.omg) | UEFI discovery and both root providers selected together | Check |
| [`legacy-timer-root-canary`](../../../tools/checks/timers/legacy-timer-root/build.omg) | Transfer of the pending acknowledgement to the interrupt entry | Check |
| [`local-apic-register-map-canary`](../../../tools/checks/timers/local-apic-register-map/build.omg) | Nine pairs of xAPIC offsets and x2APIC MSR identifiers | Check |
| [`timer-root-work-canary`](../../../tools/checks/timers/timer-root-work/build.omg) | Publish, coalesce, take once and publish again | Check or run |
| [`uefi-calling-policy-canary`](../../../tools/checks/uefi/calling-policy/build.omg) | Indirect arguments, stack copies, receiver and dispatch policy | Check or run |
| [`owned-machine-handoff-contract-canary`](../../../source/kernel/boot/uefi/build.omg) | The selected UEFI provider and the actual startup transaction | Check |
| [`x86-exception-vectors-canary`](../../../tools/checks/x86/exception-vectors/build.omg) | Exception assignments and delivery shape before timer startup | Check |
| [`x86-page-table-layout-canary`](../../../tools/checks/x86/page-table-layout/build.omg) | The canonical entry schema and its field projections | Check and run |

## Memory and firmware

The extent fixture crosses the grant boundary once and retains the linear
claim. The handoff check uses the [kernel entry](../../../source/kernel/boot/uefi/main.omg)
and its [ownership transaction](../../../source/kernel/boot/uefi/firmware/ownership/ownership.omg).
For the physical assumptions see the [boot contract](../../spec/boot/uefi_entry_handoff.md).
The hosted calling policy also checks the fifth argument at stack offset 32.
It makes no call into firmware.

## Timer ownership and wake delivery

The [caller](../../../tools/checks/timers/legacy-timer-root/main.omg)
transfers one pending acknowledgement. Run `omega --check` on each invalid
project separately. [Missing transfer](../../../tools/checks/timers/legacy-timer-root/invalid/missing_ack/build.omg)
must leave a linear value held at return. [Duplicate transfer](../../../tools/checks/timers/legacy-timer-root/invalid/double_ack/build.omg)
must read storage already consumed. The [trace reviewer](../../../tools/checks/timers/legacy-timer-root/check-terminal/main.omg)
accepts a supplied trace of the earlier PIC handler.

The wake test stores an observation before publishing the bit, then claims
and clears the bit before reading the observation. It checks sequential
coalescing and unchanged neighboring state. Run [smoke](../boot/harness.md#choosing-a-test)
for timer arrivals through the [installed handler](../../../source/kernel/boot/uefi/runtime/interrupts/timer.omg).

The legacy composition pairs vector `0x20` with IST 4 and the 100 Hz PIT
divisor 11,932. Remapping ends with both controllers masked. Timer unmasking
is a separate step. The exception policy assigns dedicated stacks to double
fault, NMI and machine check, with a current-stack fallback for other slots.

## Detached paging checks

Review the detached UEFI x86-64 validators from the repository root with the pure-Omega [reviewer](../../../tools/checks/x86/empty-page-table/reviewer/build.omg):

```sh
"$OMEGA_BIN" build --target linux_x86_64 --build-dir build/host/x86-page-canary-reviewer tools/checks/x86/empty-page-table/reviewer/build.omg
./build/host/x86-page-canary-reviewer/cathedral_x86_page_canary_reviewer review "$PWD" "$OMEGA_BIN" uefi_x86_64 - \
  "HOME=$HOME" "PATH=$PATH" "OMEGA_LIBRARY_ROOT=$OMEGA_LIBRARY_ROOT"
```

This copies the validation directory byte-for-byte into a temporary package and imports the real hardware facts and x86-64 paging geometry. Replace `-` with `linux_x86_64` on Linux x86-64 to run the binary in both native code and Psi: it accepts a clean 512-entry page, flips only the last entry's execute-disable bit, and verifies rejection. Omega checks the address, walk, single-page, and four-image validators without the boot interrupt provider.

This harness verifies Cathedral's bootstrap page-table policy for the 4-level, 48-bit canonical QEMU/UEFI-x64 profile (LA57 off, 9-bit indexes at shifts 39, 30, 21, and 12 over 4-KiB pages):

- **Canonical virtual address:** accepts only `0x0000000000000000..=0x00007fffffffffff` or `0xffff800000000000..=0xffffffffffffffff`, keeps the raw address, and extracts four 9-bit indexes plus the 12-bit offset; a pure validator recomputes them to catch drift.
- **Physical frame & detached PTE:** accepts only 4-KiB-aligned bases inside 52-bit physical space, extracts the 40-bit PFN, and builds a 64-bit PTE from caller-supplied fields without interpreting `page_size_or_pat` or choosing link/leaf roles; a companion validator rechecks alignment, range, and PFN while ignoring all thirteen other fields.
- **4-level walk, role & endpoint validators:** records the canonical split plus four steps (`pml4`, `pdpt`, `pd`, `pt`), each holding aligned table address, index, 8-byte entry address, and entry. The walk validator replays all indexes, entry addresses, PFNs, and three upper-to-lower links without reading `present`, `page_size_or_pat`, or permissions. The role validator then requires present non-large PML4/PDPT/PD links and a present PT leaf (leaving PT bit 7 as caller PAT data). The endpoint validator checks that the requested virtual base equals the canonical address with zero offset and the physical base equals the PT target.
- **Zero-page & single-entry image validators:** each 512-entry page is checked with a decreasing-fuel loop. The empty-page scan requires all fourteen fields of every slot to be zero; the single-entry scan pairs a page with a walk step (entered via explicit parenthesized call syntax), replays step geometry, requires a present entry matching all fourteen fields at its index, and requires exact zero in the other 511 slots—rejecting the entire image on any mismatch.

## Packed page-table fields

The [projection fixture](../../../tools/checks/x86/page-table-layout/main.omg)
reads and writes all fourteen fields through the production layout.
The [packed schema](../../../source/platform/drivers/facts/paging/x86_page_table_layout.omg)
uses one-bit flags and unsigned fields of 3, 40, 7 and 4 bits. The fixture
sets every bit and then changes selected fields, checking that adjacent
fields retain their values. The ordinary codec keeps byte-sized flags.

```sh
"$h" --canary-run "$PWD" "$OMEGA_BIN" linux_x86_64 x86-page-table-layout-canary "${OMEGA_LIB:--}"
```

The [schema audit](../../../tools/checks/x86/page-table-layout/check-schema/build.omg)
covers the fourteen fields, all 64 requested bit positions and the eight-byte
size and alignment. The [codec fixture](../../../tools/hosted/boot/page-entry-codec/main.omg)
separately round-trips zero, all ones and alternating patterns.

```sh
omega run --psi-work-budget 100000000 tools/checks/x86/page-table-layout/check-schema/build.omg
omega run --target linux_x86_64 tools/hosted/boot/page-entry-codec/build.omg
```

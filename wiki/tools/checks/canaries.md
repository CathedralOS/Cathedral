# Compiler and hosted checks

[Tools](../index.md) · [Projects](../../../tools/checks/) · [Command registry](../../../tools/boot/harness/projects/canary.omg)

Use the [built harness](../index.md#start-a-run) from the repository root.
A canary is a small project that exercises a particular contract. Each
name below links to the build plan the harness selects.

```sh
"$h" --canary-check "$PWD" "$OMEGA_BIN" extent-root-canary "${OMEGA_LIB:--}"
"$h" --canary-run "$PWD" "$OMEGA_BIN" linux_x86_64 timer-root-work-canary "${OMEGA_LIB:--}"
```

`--canary-check` asks the compiler to check the project. Some projects
only import a provider to check that it compiles. Use `--canary-run` for
the timer wake and UEFI calling policy assertions. The packed page-table
fixture is registered but [blocked at compile time](#packed-page-table-fields).
A successful compile alone cannot establish port traffic, firmware
behavior or interrupt delivery.

| Name | Subject | Mode |
| --- | --- | --- |
| [`uart-16550-facts-canary`](../../../tools/checks/devices/uart-16550-facts/build.omg) | COM1, register offsets, DLAB aliases and control bits | Check |
| [`extent-root-canary`](../../../tools/checks/memory/extent-root/build.omg) | Admission of one linear memory grant through the extent provider | Check |
| [`legacy-timer-root-canary`](../../../tools/checks/timers/legacy-timer-root/build.omg) | Transfer of the pending acknowledgement to the interrupt entry | Check |
| [`local-apic-register-map-canary`](../../../tools/checks/timers/local-apic-register-map/build.omg) | Nine pairs of xAPIC offsets and x2APIC MSR identifiers | Check |
| [`pic-8259-initialization-contract-canary`](../../../tools/checks/timers/pic-8259-initialization-contract/build.omg) | Masked remap of both controllers and separate timer unmasking | Check |
| [`pit-8254-programming-contract-canary`](../../../tools/checks/timers/pit-8254-programming-contract/build.omg) | Channel zero control word and low then high divisor bytes | Check |
| [`timer-root-work-canary`](../../../tools/checks/timers/timer-root-work/build.omg) | Publish, coalesce, take once and publish again | Check or run |
| [`x2apic-provider-contract-canary`](../../../tools/checks/timers/x2apic-provider-contract/build.omg) | The provider interface and its machine control requirements | Check |
| [`uefi-calling-policy-canary`](../../../tools/checks/uefi/calling-policy/build.omg) | Indirect arguments, stack copies, receiver and dispatch policy | Check or run |
| [`owned-machine-handoff-contract-canary`](../../../source/kernel/boot/uefi/build.omg) | The selected UEFI provider and the actual startup transaction | Check |
| [`x86-empty-page-table-canary`](../../../tools/checks/x86/empty-page-table/build.omg) | Detached frame, walk and page validators | Check |
| [`x86-exception-vectors-canary`](../../../tools/checks/x86/exception-vectors/build.omg) | Exception assignments and delivery shape before timer startup | Check |
| [`fatal-exception-work-canary`](../../../tools/checks/x86/fatal-exception-work/build.omg) | Fixed diagnostic writes and terminal abort | Check |
| [`x86-idt-gate-layout-canary`](../../../tools/checks/x86/idt-gate-layout/build.omg) | Gate schema and static layout policy | Check |
| [`x86-interrupt-profile-canary`](../../../tools/checks/x86/interrupt-profile/build.omg) | Prepublication policy over all 32 exception vectors | Check |
| [`x86-legacy-bootstrap-composition-canary`](../../../tools/checks/x86/legacy-bootstrap-composition/build.omg) | PIC, PIT, vector and stack assignments in one bootstrap plan | Check |
| [`x86-page-table-layout-canary`](../../../tools/checks/x86/page-table-layout/build.omg) | The canonical entry schema and its field projections | [Blocked](#packed-page-table-fields) |
| [`x86-stack-class-set-canary`](../../../tools/checks/x86/stack-class-set/build.omg) | Complete double fault, NMI, machine check and IRQ stack assignments | Check |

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
./build/host/x86-page-canary-reviewer/omega-program review "$(pwd)" "$OMEGA_BIN" uefi_x86_64 -
```

This copies the validation directory byte-for-byte into a temporary package and imports the real hardware facts and x86-64 paging geometry. Replace `-` with `linux_x86_64` on Linux x86-64 to run the binary in both native code and Psi: it accepts a clean 512-entry page, flips only the last entry's execute-disable bit, and verifies rejection. Omega checks the address, walk, single-page, and four-image validators without the boot interrupt provider.

This harness verifies Cathedral's bootstrap page-table policy for the 4-level, 48-bit canonical QEMU/UEFI-x64 profile (LA57 off, 9-bit indexes at shifts 39, 30, 21, and 12 over 4-KiB pages):

- **Canonical virtual address:** accepts only `0x0000000000000000..=0x00007fffffffffff` or `0xffff800000000000..=0xffffffffffffffff`, keeps the raw address, and extracts four 9-bit indexes plus the 12-bit offset; a pure validator recomputes them to catch drift.
- **Physical frame & detached PTE:** accepts only 4-KiB-aligned bases inside 52-bit physical space, extracts the 40-bit PFN, and builds a 64-bit PTE from caller-supplied fields without interpreting `page_size_or_pat` or choosing link/leaf roles; a companion validator rechecks alignment, range, and PFN while ignoring all thirteen other fields.
- **4-level walk, role & endpoint validators:** records the canonical split plus four steps (`pml4`, `pdpt`, `pd`, `pt`), each holding aligned table address, index, 8-byte entry address, and entry. The walk validator replays all indexes, entry addresses, PFNs, and three upper-to-lower links without reading `present`, `page_size_or_pat`, or permissions. The role validator then requires present non-large PML4/PDPT/PD links and a present PT leaf (leaving PT bit 7 as caller PAT data). The endpoint validator checks that the requested virtual base equals the canonical address with zero offset and the physical base equals the PT target.
- **Zero-page & single-entry image validators:** each 512-entry page is checked with a decreasing-fuel loop. The empty-page scan requires all fourteen fields of every slot to be zero; the single-entry scan pairs a page with a walk step (entered via explicit parenthesized call syntax), replays step geometry, requires a present entry matching all fourteen fields at its index, and requires exact zero in the other 511 slots—rejecting the entire image on any mismatch.

The harness also compiles the imported x86 page-table core through a minimal macOS ARM64 root and executes that smoke binary to test native lowering separately.

## Packed page-table fields

The [projection fixture](../../../tools/checks/x86/page-table-layout/main.omg)
reads and writes all fourteen fields through the production layout.
Omega alpha.5 and the development compiler reject the layout at field key
10 before the executable can run. The compiler reports that the fragment
source ranges do not cover the declared representation. Keep this check
separate from the two checks below. Neither exercises packed field access.

The [schema audit](../../../tools/checks/x86/page-table-layout/check-schema/build.omg)
covers the fourteen fields, all 64 requested bit positions and the eight-byte
size and alignment. The [codec fixture](../../../tools/hosted/boot/page-entry-codec/main.omg)
separately round-trips zero, all ones and alternating patterns.

```sh
omega run --psi-work-budget 100000000 tools/checks/x86/page-table-layout/check-schema/build.omg
omega run --target linux_x86_64 tools/hosted/boot/page-entry-codec/build.omg
```

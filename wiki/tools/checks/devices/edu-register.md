# QEMU EDU register qualification

[Tools](../../index.md) · [Source](../../../../tools/checks/devices/edu-register/)

The board decodes the enumerated EDU BAR0 and restricts the lab to 32-bit
identification, liveness and interrupt registers. The native canary checks
every byte offset on the first page in both directions. It also rejects a
truncated aperture, an unassigned BAR, an I/O BAR, an unexpected memory BAR
type, oversized offsets and partial transfers.

```sh
omega build --target linux_x86_64 --build-dir build/edu-register-canary tools/checks/devices/edu-register/build.omg
build/edu-register-canary/cathedral_edu_register_canary
```

On Linux x86-64 with Omega 7596166 this control and the owned and
borrowed callback controls passed. For the firmware probe the aperture owner names
`RegistersView` as `RegistersStorage in Mediated`. Borrowers use this
qualified alias across files. The [cross-file compiler issue](https://github.com/CathedralOS/Omega/issues/30983)
affects the expanded spelling on 7596166. Keep the alias on that compiler.

With [Omega #31009](https://github.com/CathedralOS/Omega/pull/31009)
at `f46424646c04` and its matching library, the original expanded spelling
built and passed all six QEMU configurations. Negative controls still
rejected writing the read-only identification field and moving the
register block out of borrowed storage.

## Device observations

On QEMU 10.0.13, q35 with OVMF assigned a 1 MiB memory BAR at
`0x80000000` when EDU was the only add-in device. Identification returned
`0x010000ed`. With memory decoding enabled and bus mastering disabled,
writing `0x13579bdf` to liveness returned `0xeca86420` on readback.
Raising bits 0 and 1 separately and acknowledging them separately produced
status values 0, 1, 3, 2 and 0. The IOAPIC input stayed asserted until both
bits cleared.

| EDU BDF | PCI interrupt pin | PCI interrupt line | Observed IOAPIC input |
| --- | ---: | ---: | ---: |
| 00:01.0 | 1 | 255 | 21 |
| 00:02.0 | 1 | 255 | 22 |
| 00:03.0 | 1 | 255 | 23 |

These observations came from QEMU's device model before running Cathedral.
PCI interrupt line 255 supplies no usable route. Guest integration needs the
platform's PCI interrupt routing information for the enumerated function.

### Delivery to the local APIC

The 120-byte MADT for these q35 boots described I/O APIC 0 at `0xfec00000`,
GSI base 0 and enabled CPU APIC ID 0. The EFI probe now reads the complete MADT through the live EFI memory map.
It requires a unique I/O APIC at this address and GSI base, an enabled xAPIC
CPU 0 and an effective local APIC address of `0xfee00000`. It walks to the
end of the table so a later duplicate or address override is visible. The
same native check accepts the captured table on standard input.

Both the kernel and the firmware probe now reject mixed interrupt models
even when the q35 matches come first. The [hosted cases](../../../../tools/checks/acpi/apic/main.omg)
cover a trailing GIC distributor, I/O SAPIC and unknown extension. Both
Omega 51901d1fca68 and 7c4e09cba19 passed. Rebuilding the firmware probe
with f60505df4a11 and repeating the nine q35/OVMF boots reproduced all
exit codes and GSI bytes, including empty outputs for absent and duplicate
devices. Probe SHA-256 was
`650fb0a258e87f0c5037e3f2789bee84147108725e8d7a5b620dde3c73cb06c5`.

The stock kernel rebuilt with 51901d1fca68 (SHA-256
`f3b13a773ebf60e7bd316220a55cc6e55d126a671b1d87d797939613e59980eb`)
passed direct stock smoke and the EDU window run with the bundle below
on QEMU 10.0.13 and OVMF 2025.02. The latter matched the earlier log from
the supervisor translation check through GSI 16, all five IPC phases and
the zero return. This exercises the existing supervisor register check.

```sh
build/edu-register-canary/cathedral_edu_register_canary madt < madt.bin
```

With a second CPU, OVMF supplied another processor record and the EFI check
also passed. Checksummed table variants accepted a valid local APIC address
override and rejected duplicate controllers, duplicate CPU 0, conflicting
overrides, a disabled CPU 0, a missing controller, a wrong address or GSI
base and a malformed entry length.

The controller returned `0x00170020`
from IOAPICVER (24 inputs). A native canary checks the board's physical
fixed-delivery entry encoding, GSI bounds, polarity and trigger bits, and the
status checks needed before replacing an existing masked entry.

| EDU slot | Firmware GSI | IOREGSEL low / high | CPU interrupt request |
| ---: | ---: | --- | --- |
| 1 | 21 | 0x3a / 0x3b | 81, level |
| 2 | 22 | 0x3c / 0x3d | 81, level |
| 3 | 23 | 0x3e / 0x3f | 81, level |

With the isolated VM stopped, qtest masked the existing entry, programmed
destination 0 and a masked level-triggered vector 81, then unmasked it.
Raising EDU IRQ bit 0 produced low word `0xc051` and QMP `info lapic` showed
`IRR 81(level)` on CPU 0 in each slot. Acknowledging the device cleared its
status while remote IRR stayed set. A directed EOI carrying vector 81 at
I/O APIC offset `0x40` cleared remote IRR and left `0x8051`. This last write
lets the stopped-CPU fixture observe controller completion. Guest delivery
still requires a live interrupt handler, local APIC EOI and an authorized
waiter.

### Firmware routing data

The q35 DSDT from the first slot test was 8,309 bytes (SHA-256
`093577785b30fd2eaae8eebe8e9d6f4875865b1ab69302537ff76e7e0444dd44`).
After `_PIC(1)`, the PCI root's `_PRT` returns 128 entries. ACPICA 20250404
evaluated all 128 rows, four pins per device across slots 0 through 31.
The canary retains the observed link suffix in firmware order. It stages each
four-field package in the canonical AML object store, resolves the relative link
from the PCI0 scope, and checks each device/pin query against its row and
absolute link path. Truncated traversal budgets, a trailing package member
and an oversized namespace exercise failure paths. Rows 4, 8 and 12
cover INTA on devices 1, 2 and 3. Each row specified
all functions and source index zero. The link devices were `\_SB.GSIF`,
`\_SB.GSIG` and `\_SB.GSIH` respectively. Their `_CRS` buffers were:

```text
GSIF  89 06 00 09 01 15 00 00 00 79 00
GSIG  89 06 00 09 01 16 00 00 00 79 00
GSIH  89 06 00 09 01 17 00 00 00 79 00
```

The native canary passes these bytes through Cathedral's resource template
validator, interrupt selector and indexed IRQ reader. It checks level,
active-high, shared consumer interrupts with GSIs 21, 22 and 23, and rejects
a truncated template and an absent descriptor. Selection accepts a caller-owned slice of decoded
rows. Guest integration still needs to evaluate firmware AML, supply those rows
and route the selected GSI to an interrupt waiter.

### Resolve link resources from an AML namespace

The 200-byte DSDT in the pinned Rust test
`package_name_references.rs::prt_source_name_is_resolved_to_a_link_object`
exercises three routes. Assemble that test's ASL using iASL -oa, then run
The built-in native regression runs both the original 200-byte PRTTST table
and the method/alias variant. Individual changes to either IRQ mask or the
direct GSI each fail the original three-route check.
[Original DSDT and route assertions](../../../../tools/checks/devices/edu-register/routing/pinned_link_objects.omg)

~~~sh
build/edu-register-canary/cathedral_edu_register_canary links < /tmp/prt-links.aml
~~~

The canary loads the complete table, decodes the named _PRT Package from its
object store and follows each selected link to its own _CRS Buffer. Device
1 INTA resolves through the absolute LNKA name to IRQ 11. Device 2 INTB
finds LNKB in the parent scope and selects IRQ 10. Device 3 INTC supplies
GSI 19 directly. Each link returns exactly one IRQ. The check rejects a
truncated DSDT and checksum-correct variants changing any of the three IRQs.
[Native check](../../../../tools/checks/devices/edu-register/routing/pinned_link_objects.omg)

The same command accepts a method-defined `_PRT`. The default host run also
checks a 212-byte variant of PRTTST in which the method returns the three
rows and its first row names an alias of LNKA. After method return, the
decoder finds the original Device and its `_CRS`. The native check and ACPICA
20250404 identify LNKA and LNKB. Replacing the second link
with an Event or selecting a missing resource index fails the host check.

### Check the raw routing package

The disassembly identifies `\_SB.PCI0.PRTA` as the static package returned
by the APIC-mode branch of `_PRT`. In the DSDT with the hash above its
1,852-byte AML initializer starts at byte 2,673. Given the whole DSDT, the
canary validates the signature, length, checksum, revision and creator, walks
its declaration scopes and looks up the initializer by absolute path. The
capture offset below is only needed to reproduce the raw-package test. The
command accepts up to 16 KiB on standard input.

```sh
build/edu-register-canary/cathedral_edu_register_canary - < dsdt.aml
dd if=dsdt.aml bs=1 skip=2673 count=1852 status=none | build/edu-register-canary/cathedral_edu_register_canary -
```

The extracted package has SHA-256
`4a4921794c368dd0c1c9e42a7fd66cd41d92064c7f2fae38aab88df8c2386f1b`.
The canary parses the entire package for each query and compares all 128
selected rows and link paths with the independent ACPICA evaluations. Inserting
`Name (TST0, One)` at the start of the DSDT payload and repairing the length
and checksum moves the package six bytes. The same full-table command covers
all rows in the relocated capture.

For a complete DSDT the Q35 resolver loads the original `PICF`, `_PIC`
and `_PRT` into a private namespace. The PCI root method
retains its lexical scope. After each call to `_PIC`, the canary reads back
the named integer and runs the original `_PRT` control flow. At a terminal
`Return(NameString)` the engine supplies the selected name and AML scope.
The canary resolves that Name in the PCI root, then decodes its initializer
directly from the checksummed DSDT. This lets the 128-row packages stay in
the table outside the interpreter's 64-object store.

ACPICA 20250404 evaluated all 128 `QROW` queries separately after
`_PIC(0)` and `_PIC(1)`. They selected LNKA–LNKH and GSIA–GSIH respectively.
The native canary checks all 256 selections on the original and relocated
DSDTs. Changing the Store source from Arg0 to Zero or making the APIC branch
return the PIC package fails with a repaired SDT checksum. The EFI witness runs the same method evaluator on a fresh copy of the active
DSDT. It checks INTA for each of the three EDU slots in both interrupt models.
The check precedes BAR discovery, so it also runs when EDU is absent.

For APIC mode, the canary follows the link returned by the selected row. It
requires a unique Device declaration, reads its PNP0C0F hardware ID, checks
the complete static `_CRS` Buffer and selects the descriptor at the row’s
source index. The hosted check covers all eight links with the four pins
of devices 0 and 25. ACPICA 20250404 returned one level-triggered, active-high,
shared consumer interrupt from each link, with GSIs 16 through 23. The EFI
check covers INTA on slots 1, 2 and 3.

### Resolve the enumerated endpoint

The board-specific ACPI package accepts one complete q35 DSDT, a PCI device
number and a zero-based interrupt pin. It checks the table and resolves its
own APIC-mode package before looking up the link. A supported link yields
one GSI. Invalid inputs and unsupported firmware return `Unavailable`.
The hosted checker and EFI guest both call this entry point.
[Endpoint resolver](../../../../source/platform/libraries/acpi/q35_routing/endpoint.omg)

The EFI guest keeps a checked copy of the active DSDT. It takes the device
and zero-based interrupt pin returned by PCI discovery, selects the APIC
package returned by the firmware methods and resolves the matching link’s
current GSI. Function-wildcard rows cover multifunction endpoints. The
guest writes the GSI as one byte to the QEMU debug console before reporting
the slot and function through debug-exit. Add
`-debugcon file:gsi.bin -global isa-debugcon.iobase=0xe9` to capture it.

The native query takes a decimal device, zero-based pin and expected GSI.
For example, read INTA for PCI devices 1 and 25 from the same table.

```sh
build/edu-register-canary/cathedral_edu_register_canary route 1 0 21 < dsdt.aml
build/edu-register-canary/cathedral_edu_register_canary route 25 0 16 < dsdt.aml
```

The q35 query builds its namespace from the firmware's PCI0 Device and
GSIA through GSIH declarations. A nearer PCI0 binding takes precedence over
the system-bus binding. A local link returning GSI 19 replaces the outer
GSI 21 in a checksummed DSDT variation. An integer or named Field in the
same position prevents routing. ACPICA independently returned the local
resource bytes and found no child `_CRS` on the integer or Field.

An interrupt link can also be an AML Alias. In a q35 DSDT variation,
`PCI0` contains a link Device `ACTL` with GSI 19, `Alias (ACTL, ALNK)`
and `Alias (ALNK, GSIF)`. The native route query selected 19 for device 1
pin 0. ACPICA returned the same eleven resource bytes for
`GSIF._CRS` and `ACTL._CRS`. A broken or circular local alias prevented
routing through the outer GSIF. Alias source lookup starts at the declaring
scope, even when the destination is absolute. Enclosing-scope searches and
alias chains share one work budget. [Lexical lookup fixtures](../../../../tools/checks/devices/edu-register/namespace/static_alias_checks.omg)

### Reproduce the first row

Start the emulator with local QMP and qtest sockets. `OVMF` is a combined x86-64 OVMF image.

```sh
run=$(mktemp -d)
qemu-system-x86_64 -machine q35,accel=tcg -nodefaults -m 128M -display none \
    -serial none -monitor none -bios "$OVMF" -device edu,id=cathedral-edu,addr=01.0 \
    -qmp "unix:$run/qmp,server=on,wait=off" -qtest "unix:$run/test,server=on,wait=off" \
    -qtest-log /dev/null &
```

Connect to the QMP socket with `socat - UNIX-CONNECT:"$run/qmp"`. Issue
`{"execute":"qmp_capabilities"}` followed by `{"execute":"query-pci"}`.
After firmware has assigned the memory BAR, issue `{"execute":"stop"}`.
In another terminal, connect to the test socket. Use its actual path and
the addresses from this run. The following qtest commands apply to the BDF and
BAR in the first row. For this isolated EDU fixture enable only memory decode
in the device's PCI command word.

```text
outl 0xcf8 0x80000800
inl 0xcfc
outl 0xcf8 0x80000804
outw 0xcfc 0x2
inw 0xcfc
irq_intercept_in ioapic
readl 0x80000000
writel 0x80000004 0x13579bdf
readl 0x80000004
readl 0x80000024
writel 0x80000060 1
readl 0x80000024
writel 0x80000060 2
readl 0x80000024
writel 0x80000064 1
readl 0x80000024
writel 0x80000064 2
readl 0x80000024
```

QMP `{"execute":"quit"}` closes the emulator. Repeat with slots 02 and 03,
using their corresponding configuration addresses. Register semantics are
defined by the [QEMU EDU specification](https://www.qemu.org/docs/master/specs/edu.html).

## Firmware BAR discovery

The [UEFI probe](../../../../tools/checks/devices/edu-register/firmware/main.omg) scans all 32 bus-zero slots and each
populated multifunction device. It calls the boot platform's actual PCI configuration code before a
driver takes the device. The platform reads the BAR0 sizing mask with address
decoding, bus mastering and INTx disabled, restores and reads back BAR0, and
restores the original command word with bus mastering clear. Config writes
touch only the low 16 bits of command/status.

Before scanning PCI, the guest follows the ACPI 2.0 GUID in the EFI
configuration table. The [boot reader](../../../../source/kernel/boot/uefi/firmware/configuration/configuration.omg)
checks the EFI system table header and CRC, bounds the scan to 256 entries,
and rejects a null or duplicate match. The active firmware session authorizes
read-only views of the entries and the 36-byte RSDP prefix. The guest passes
a copy to the platform parser and requires a revision-2 RSDP with a nonzero
XSDT address. Two modified copies exercise the checksums independently,
including a bad legacy checksum compensated in the extended checksum. Status
37 signals a failed ACPI check.

The probe also acquires the active EFI memory map and follows the live XSDT to
the unique FADT and then to its DSDT. Each header and complete table must lie
in readable ACPI reclaim or ACPI nonvolatile memory. The reader checks the
descriptor version, stride, arithmetic and buffer identity, accepts adjacent
ACPI descriptors in either order and rejects gaps and overlaps. The XSDT and
FADT buffers hold up to 4 KiB each. The canary's DSDT buffer holds up to 16 KiB.
The platform parser verifies each complete checksum. Corrupting the final byte
of the copied DSDT must produce a checksum error.

Build the guest from the repository root and copy it into an empty ESP directory.
Omega `759616677ecea7dd245f66ebfa406ae6cf7ba023` builds the complete probe including both AML
methods, the live MADT walk and the register transfers.

The earlier table-chain-only version passed all four boots with stock Omega `ab36a529ac6`.
For the larger method interpreter, that revision and `f57df1e5d5c` stop during
register allocation. The full probe passed all four boots with Omega
`c7cc604068e` and the installed-symbol padding verification change recorded
in the [kernel handoff](../../../../TASKS_RUST.md). Its physical entry switches
to the image-backed stack before the first call.
On the same OVMF image, Omega `3b822fb2e60` generated an EFI binary that
stopped on an invalid-opcode exception at image offset `0x1033` in a
`vpxor` instruction with CR4.OSXSAVE clear.

```sh
omega build --target uefi_x86_64 --build-dir build/edu-firmware tools/checks/devices/edu-register/firmware/build.omg
mkdir -p build/edu-esp/EFI/BOOT
cp build/edu-firmware/cathedral_edu_pci_probe.exe build/edu-esp/EFI/BOOT/BOOTX64.EFI
qemu-system-x86_64 -machine q35,accel=tcg -cpu Haswell -m 256M -smp 1 -nodefaults -no-reboot \
  -display none -serial none -monitor none -bios "$OVMF" \
  -drive format=raw,file=fat:rw:build/edu-esp -device isa-debug-exit,iobase=0xf4,iosize=4 -device edu,addr=01.0
```

Set `OVMF` to a combined x86-64 OVMF firmware image. QEMU 10.0.13 returned
status 67 with EDU at 01.0, 69 at 02.0, 71 at 03.0 and 33 with the EDU
device omitted. The board's [EDU discovery](../../../../source/kernel/boot/uefi/runtime/devices/edu/edu_discovery.omg)
scans all populated functions on the root bus and reads the PCI interrupt pin.
It qualifies a single conventional endpoint and reports its slot, function,
assigned BAR and zero-based pin. Multiple EDU devices are ambiguous. The
probe records each EDU BAR and command word before discovery and checks them
afterwards. Only the qualified function may have bus mastering cleared.
For the multifunction case, use `-device pci-testdev,addr=02.0,multifunction=on
-device edu,addr=02.1` (expected exit 133). Two EDU functions at 01.0 and 02.0
produce exit 39 and retain both sets of original configuration values. Status 35 means
the guest observed a restoration mismatch. Userspace admission and interrupt
waiter retirement still require the dedicated Cathedral guest profile.

### Firmware cache attributes before ExitBootServices

The EFI canary queries the PI DXE Global Coherency Domain for the entire
first register page before enabling EDU memory decoding. It locates the
unique DXE Services GUID in the checked EFI system table, checks the DXE
table signature, revision and header size, then calls
`GetMemorySpaceDescriptor` through that table. It requires memory-mapped
I/O with current UC attributes. It also queries its own stack page and
requires system RAM with current WB attributes.
[DXE query](../../../../source/kernel/boot/uefi/firmware/gcd/memory.omg)

On q35/OVMF the BAR at `0x81000000` lay inside the range beginning at
`0x80200000` with length `0x5fe00000` and attributes `0x01`. A separate
query at `0x01000000` returned system RAM with attributes `0x08`.
Hosted cases distinguish capabilities from current attributes and exercise
conflicting cache bits, partial pages, unaligned addresses and overflowing
ranges. The firmware result applies before the kernel switches CR3.
[Descriptor checks](../../../../tools/checks/devices/edu-register/tables/gcd_descriptors.omg)

### Guest register transfers

The EFI guest borrows one 104-byte register view of the discovered BAR. Its
resource profile describes five aligned four-byte fields with individual read
and write permissions. Reserved gaps have no accessor. The same view remains
live through every operation in the probe. [Register view](../../../../source/kernel/boot/uefi/runtime/devices/edu/edu_aperture.omg) The probe enables memory decoding, masks
INTx and verifies that bus mastering stays clear. It reads the device ID,
writes `0x396c08e1` to liveness, observes `0xc693f71e` and restores the
previous value. It raises IRQ status bits `0x21`, acknowledges bit zero,
observes `0x20` and clears the remaining status. At the same four points the
guest reads bit 3 of the enumerated function’s PCI Status register. It is
clear at idle, set after the raise, still set after partial acknowledgement,
and clear after the final acknowledgement. INTx delivery stays disabled
throughout this register check. Byte and unaligned writes,
writes to the ID, reads from the raise register and writes to DMA control
are refused. The guest restores and reads back the PCI command word before
reporting success. These checks run at each single-device placement above.

The EFI guest also borrows the selected I/O APIC entry while it is masked and
idle. It saves the old words, stages CPU 0 and masked level-triggered vector
81, reads both words back, then restores and verifies the original entry and
IOREGSEL. Each selector or data transfer uses one aligned 32-bit external
access. The firmware retains its IDT throughout the test.

## Kernel translation of the selected register page

The [EDU profile](../../../../tools/boot/profiles/edu-window.json) starts an
unprivileged supervisor. After activating its page tables, the kernel enumerates the
root bus and walks the active CR3 for the first page of the unique EDU BAR.
It checks the identity translation, write permission at every level, a
supervisor-only leaf, effective execute-disable and reserved bits in huge
leaves. The witness reads page tables and leaves the register lease to the
driver. [Page walk](../../../../source/kernel/boot/uefi/lab/memory/mapping/device_window.omg)

With handoff version 6 the kernel retains a bounded DSDT copy and the
endpoint coordinates. It verifies that all eight candidate Q35 links are
masked and idle, then checks and restores register liveness. Only then can
the [userspace driver](../../../architecture/platform/firmware.md#optional-acpi-compatibility-driver)
read the snapshot through device ID 2. The supervisor checks an ungranted
launch and a granted launch of the same program. Only the latter must
return GSI 16 for the fixture at 19.0. The supervisor then runs the shared
IPC lab. The runner requires the ordered witnesses and `Returned(0)`.
A missing or ambiguous device cannot qualify this profile. Ordinary boot
requires neither the device nor the interpreter.

## Borrowed state in the installed interrupt work callback

The kernel's exclusive interrupt work owns the scheduler RAM. A register driver
also needs the bounded EDU register grant to remain live across syscalls. One
implementation borrows the existing RAM run and retains the grant beside that
borrow. Its static callback takes a state type parameterized by the RAM
lifetime. The earlier guest compiler resolves a direct call on this type but
rejects passing the method as a static callback. Omega 2bc3a70c706 accepts
the Linux case. [Compiler and firmware results](#lifetime-qualified-work-on-omega-2bc3a70c706)

This Linux program isolates the compiler dependency using one borrowed integer.
Save it as `main.omg`.

```omega
data State<'ram> { ram: @'ram mutable u64; }
trait Work<T> { machine run(state: @mutable T) -> u64; }
Worker<'ram> satisfies Work<State<'ram>> {
    machine run(state: @mutable State<'ram>) -> u64 { $state.ram }
}
machine call<T, const Run: Work<T>::run>(state: @mutable T) -> u64 { Run(state) }
machine enter<'ram>(ram: @'ram mutable u64) -> u64 {
    mutable state: State<'ram> = State { ram: ram };
    call::<State<'ram>, Worker::<'ram>::run>(@mutable state)
}
public machine entry() crashes? Trap {
    mutable ram: u64 = 42;
    transition enter(@mutable ram) == 42 { true -> {}, false -> {crash Trap;} }
}
```

Use this `build.omg` in the same directory.

```omega
use main.omg;
machine build(builder: @mutable BuildPlan) {
    builder.product = BuildProduct::Application { name: "borrowed_work_callback" };
    Build::bind(builder, linux_x86_64::ProgramEntry, |main|::entry);
}
```

Both Omega `f57df1e5d5c` (the guest compiler) and `3b822fb2e60` reject
`omega --check --target linux_x86_64 build.omg` at the call inside `enter`.
The diagnostic is “a static callback application needs an exact named machine
and its static arguments.” Writing `Worker::run` without the lifetime gives
“must satisfy the exact requirement of Run” instead.

Two control programs compiled and exited with zero on both revisions. The first
calls `Worker::<'ram>::run(@mutable state)` directly inside `enter`. The second
keeps the callback registration and uses a state with an owned `u64` and a
monomorphic worker. The completion condition for the borrowed form is for the
program above to compile and return zero with the static registration intact.
A release build of Omega `bc8c9a65642` produced the same diagnostic on the
lifetime-qualified registration. Both controls compiled and exited zero on
that revision as well. Firmware register and routing tests can run independently.

## Owning the RAM run in interrupt work

A second implementation keeps the scheduler RAM run and the optional 104-byte
EDU grant in an owned work structure. The hosted control allocates one RAM
page, invokes the static callback, checks both writes returned 42, retires
the run and returns the page. It ran on Linux with Omega `f57df1e5d5c` and
`bc8c9a65642`. [Control](../../../../tools/checks/devices/edu-register/owned-work/main.omg)

```sh
omega build --target linux_x86_64 --build-dir build/edu-owned-work tools/checks/devices/edu-register/owned-work/build.omg
build/edu-owned-work/cathedral_owned_work_control
```

To reproduce the compiler dependency, copy that package into a temporary
directory. Replace the two lines that set `state.value` and call
`write_first` in `Worker::run` with this call.

```omega
write_both(cells, @mutable state.value)
```

Add the helper below to the same file. Both compilers reject
`omega --check --target linux_x86_64 build.omg` in the copy with
“memory access backing path is unresolved in machine `write_both`”.

```omega
machine write_both(cells: @mutable [Cell], other: @mutable u64) -> u64 {
    $other = 42;
    write_first(cells, $other)
}
```

In the separate UEFI integration experiment the callback borrowed the
scheduler slice and kept the owned register grant beside it. Opening the
EDU view in the register syscall requires a synchronous
`ResourceProfileSupply` invocation. Omega `bc8c9a65642` rejects that effect
in `StaticInterruptWorkWithState::run`. The installed callback permits
machine control, port I/O and interrupt control. The startup witness can
open the view before installation. Passing that already-open view to the
installed callback still needs a supported lifetime and backing
representation. The hosted control exercises ordinary RAM only.

### Callback qualification on Omega 9ab265bbc6f

The release compiler and standard library both came from
`9ab265bbc6f095c6defd57e613f99231e6733ca0`. The unchanged Cathedral kernel
at `c7c07478` passed the UEFI source check (269 source files). An experimental
kernel carrying an owned RAM run and the register mapping stopped in `drive`
with “memory access backing path is unresolved.” The Linux controls above
isolate the compiler requirements independently of firmware.

| Linux x86-64 case | Build exit | Program exit |
| --- | ---: | ---: |
| Lifetime-qualified borrowed state passed to the static callback | 1 | — |
| Direct call with the same borrowed state | 0 | 0 |
| Registered callback with plain owned state | 0 | 0 |
| Registered callback with an owned RAM run | 0 | 0 |
| Owned run and a sibling field passed to `write_both` | 3 | — |

The first diagnostic requires “an exact named machine and its static
arguments.” The last reports an unresolved backing path in `write_both`.
The guest milestone still needs a callback that retains register access and
scheduler state across syscalls, followed by delivery, acknowledgment,
retirement and regrant to a replacement driver.

### Callback qualification on Omega 1281ed2164d

A release build of Omega and its matching library at
`1281ed2164d253ab221e1ec72cda90745d6519b6` checked the 269 source files of
the Cathedral kernel at `7ef1a16d9953`. The five Linux controls above gave
the same build and execution outcomes as the previous pin. The borrowed
callback still needed an exact named machine and its static arguments.
The paired RAM/sibling-field control reached the backing-path diagnostic
in `write_both`.

Two UEFI variants kept the mediated register grant alongside scheduler
RAM. Moving the mapping into `drive` and borrowing that owned mapping in
place both stopped before code generation. The checker reported
“memory access backing path is unresolved” in `drive` in each case.

Opening the view before borrowing the RAM slice exposed two other limits.
A shared continuation after the open reported differing logical claim
frontiers. Returning separately from each branch instead reached the check on
moving the exclusive callback state into a local and replacing it with Entered.

A record then kept both grants in place in the installed callback state.
Each branch borrowed the scheduler slice only after selecting its window.
This version reached the entry contract. Opening the window needs a synchronous
`ResourceProfileSupply` invocation, while the installed callback admits none.
The checker also reported unresolved helper accesses in
`install_bootstrap_interrupts`. A live run still needs an already-open,
bounded register view that can cross installation with its backing lifetime.

The regular Cathedral EFI image at `e42e4b4329b2` passed the QEMU 8.2.2
smoke verifier with W^X, syscall and fault handling, and eight timer wakes.
The EDU callback still needs its own live driver interrupt, acknowledgement,
retirement and relaunch witness.

### Callback qualification on Omega a050eb83cf2

The release compiler and its library came from Omega
`a050eb83cf2b5cace7a20cbf1f88264c5323ca40`. It checked all 269 sources
in the stock Cathedral kernel at `b0845951a9c3` for `uefi_x86_64`.

| Linux x86-64 control | Build exit | Program exit |
| --- | ---: | ---: |
| Installed callback retaining a lifetime-qualified borrow | 1 | — |
| Direct call with the same borrow | 0 | 0 |
| Installed callback with plain owned state | 0 | 0 |
| Installed callback with an owned RAM run | 0 | 0 |
| Owned RAM and sibling field passed to `write_both` | 3 | — |

The borrowed callback failed static specialization at `enter`. The
sibling-field control reached the compiler's unresolved backing-path
diagnostic in `write_both`. The direct and owned callbacks ran to completion.

| Experimental UEFI callback state checked with the same compiler | Check exit | First blocking operation |
| --- | ---: | --- |
| Owned RAM run and mapping in the callback based on `bf511151acb9` | 3 | The backing path in `drive` is unresolved. |
| Register extent stored inside the zero-initialized kernel work state based on `e2ca02ec338a` | 1 | `Run::initialize_zeroed` requires a plain non-linear element without cleanup. |
| Record with separate RAM and mapping members based on `bf511151acb9` | 3 | The installed `run` callback declares no invocation. Opening its window contributes a synchronous `ResourceProfileSupply` invocation. The checker also reports unresolved helper accesses in `install_bootstrap_interrupts`. |

The live EDU test needs a bounded register view that can be opened before
callback installation and retained alongside scheduler state, with its
backing lifetime preserved. The guest interrupt, acknowledgement,
withdrawal and regrant sequence remains open.

### Callback qualification on Omega 74c37635a2a

Omega revision `74c37635a2ab4ce83bc5bc8c5e33aafa5d92a903` checked all
269 stock UEFI kernel sources at Cathedral `6d9113fc90e6`. Its Linux release
compiler used the library from the same checkout. Three Linux controls
built and exited zero: a direct call borrowing the register view, an
installed callback owning plain state, and an installed callback owning a RAM
run. Installing the callback with a lifetime-qualified borrow failed static
specialization in `enter` (exit 1). Passing a RAM run and its sibling member
to `write_both` failed backing-path verification (exit 3).

The same compiler checked the three complete kernel placement experiments
in the [previous qualification](#callback-qualification-on-omega-a050eb83cf2).
The owned mapping stopped at `drive` with an unresolved backing path
(exit 3). Putting the extent inside the zeroed work state failed the
non-linear-element requirement at `Run::initialize_zeroed` (exit 1).
Keeping it in a separate member stopped at `install_bootstrap_interrupts`
and the callback's missing `ResourceProfileSupply` invocation (exit 3).

A full build of the stock kernel with this compiler passed source checking
and emitted the terminal Psi manifest. Native artifact composition then
rejected installed handler `MachineId(16)` because the function padding
differed from its checked placement. This stopped EFI publication before
QEMU launch. On the same Cathedral revision the previously qualified guest
compiler `f57df1e5d5c` published an image and passed the full smoke boot.
[Image hash and guest configuration](#full-kernel-boots-after-the-aml-changes)

The guest driver needs a pre-opened, bounded register view whose backing
lifetime survives callback installation alongside scheduler RAM. Its live
qualification requires the driver to read inverted liveness, wake on its
interrupt, acknowledge it, cancel a blocked wait on retirement, and obtain
a fresh grant on relaunch.


### Lifetime-qualified work on Omega 2bc3a70c706

With the matching bundled library, the unmodified single-borrow program
above checked, built and exited zero. The direct-call and owned-word
controls also exited zero. The hosted two-borrow program passes the
original RAM lifetimes to a static callback that copies a word into the
caller's observation slot. It repeats the call with a second value and checks
both results. To run it from
the Cathedral root, use the selected compiler and its library.

```sh
omega build --target linux_x86_64 --build-dir build/edu-borrowed-work tools/checks/devices/edu-register/borrowed-work/build.omg
build/edu-borrowed-work/borrowed_edu_work
```

The firmware comparison used Cathedral `26406a21`. The direct EDU firmware
probe published an EFI image and passed all seven q35/OVMF placements.
In the alternate probe the callback retained
an already opened `CLayout<Registers> in Mediated` and a mutable RAM word.
Its first register operation copied the identification value into RAM.
Both the static callback and a direct call on that same record reached
native compilation, where the compiler could not establish the placed
register read's backing. The static variant passed the 319-file source
check. The dedicated driver's interrupt wait and regrant still require
a live ring-3 qualification.
[Hosted control](../../../../tools/checks/devices/edu-register/borrowed-work/main.omg) · [Omega callback change](https://github.com/CathedralOS/Omega/pull/14690)

In the kernel experiment, both a retained extent and a pre-opened register
view reached the diagnostic “substituted service lacks a portable application
identity”. On Linux a `boundary trait Work<T>` with an explicit
`invokes Work<T>` reproduced it. Removing that invocation in the isolated
control or passing owned scalar state allowed source checking. Omega later
changed how it identifies these services. [Omega service-identity change](https://github.com/CathedralOS/Omega/pull/14743)

The unchanged kernel sources at Cathedral `c8e37c4e` passed the 269-file
check. The normal kernel builder emitted the terminal Psi and supplied its
reviewed bootstrap and interrupt-delivery assumptions. Native composition
then rejected the placement of installed handler `MachineId(21)` because
the function padding differed. This compiler produced no full kernel EFI
image for a ring-3 boot.

### Reading the EDU ID inside a firmware callback

The firmware probe lends the already opened, 0x68-byte EDU register view to
a statically selected callback as a second argument. The callback's work
state borrows a RAM word where it writes the full 32-bit value from BAR0
offset zero. The caller requires a successful read, the expected low 16 bits
and equality with a second read from the original view before exercising
liveness, interrupt status and acknowledgement. The method declares the RAM
lifetime, so this arrangement also builds on Omega `f9741def776`.
[Register callback](../../../../tools/checks/devices/edu-register/firmware/register_sample.omg) · [Caller](../../../../tools/checks/devices/edu-register/firmware/guest_registers.omg)

The kernel interrupt contract takes a shared interrupt context and one
exclusive work-state argument. The firmware probe exercises a different
call signature. The ring-3 lease and wake-up still need their own guest run.

### Full kernel boots after the AML changes

The standard UEFI kernel booted from clean build directories with stock
Omega `f57df1e5d5c` and its matching library for the guest, and
`3b822fb2e60` for the Linux host tools. These runs used QEMU 8.2.2,
OVMF 4 MiB and 256 MiB guest RAM. The smoke verifier observed W^X,
eight timer wakes, a successful Ring-3 syscall and a contained Ring-3 fault.

| Cathedral revision | EFI image SHA-256 | Launch to fault marker |
| --- | --- | --- |
| `3cecf6470bf9` | `960d41396000b8eae3117d977563ebae9e1c2cb90d42f0a9b857243ae0d22554` | 7.157 s |
| `e3ae66419fae` | `dea2f2c721414cf2eb98ba7fc52410dfd5ed8b914577db7f9fa643835e9a1960` | 10.050 s |
| `42bd2b48fcd9` | `c78d796c09d64bef8a00193bc4091d318d2d96577bcab5fb703ffc94ca84966e` | 7.038 s |
| `6d9113fc90e6` | `3049e490d9e53bac371a8771e3baf4865294fbaabbea9e4fd4ed337e73ba7c3d` | 11.210 s |

On the earlier Cathedral revision `aaeefe48f871`, Omega `f9741def776`
rejected the full kernel's installed handler placement at native artifact
validation. Using `3b822fb2e60` as the guest compiler stopped at the
interrupt entry ABI check. Select the guest compiler explicitly when
repeating the full boot.
[Boot harness](../../boot/harness.md)

## Cache type of the kernel’s EDU register page

A QEMU 8.2.2 q35/Haswell guest with 256 MiB RAM and EDU at 19.0 finished
the shared IPC suite. After the final kernel CR3 switch, QMP reported
BAR0 at 0x81000000. The active CR3 was 0x0178A000 and its 2 MiB
identity leaf was 0x810000E3. PWT, PCD and huge-page PAT were all zero.
The stopped CPU's migration stream supplied the following architectural values.

| CPU state | Value |
| --- | --- |
| IA32_PAT | `0x0007040600070406`, entry zero is WB |
| IA32_MTRR_DEF_TYPE | `0xC06`, MTRRs enabled with WB as the default |
| Variable pair 0, base and mask | `0x80000000`, `0xFF80000800` |
| Variable pair 1, base and mask | `0x800000000`, `0xF800000800` |
| Variable pairs 2 through 7 | All zero |

Pair zero selects UC from 0x80000000 through 0xFFFFFFFF. The Intel SDM
volume 3A memory-type combination table gives UC for MTRR UC and PAT WB.
The [native memory-type check](../../../../tools/checks/devices/edu-register/namespace/cache_checks.omg) replays the real variable
ranges, checks ordinary RAM at the kernel root and disables pair zero to
check the result changes. It also covers disabled MTRRs, the default type,
overlapping valid ranges and page bounds. This qualifies the captured guest
configuration. Runtime admission on a different CPU needs its own evidence.

To repeat the observation, stage the kernel and the startup bundle on a raw
FAT volume. Boot with EDU at 19.0, wait for the initial task to return zero,
then stop the CPU through QMP. Use `query-pci` for BAR0 and the monitor's
`info registers`, `xp /1gx` and `gva2gpa` to walk the translation. Migrate
the stopped machine to a local stream and decode it with QEMU 8.2.2's
`scripts/analyze-migration.py -f <stream>`. In the `cpu` section inspect
`env.pat`, `env.mtrr_deftype` and `env.mtrr_var`. QEMU rejects a writable
virtual FAT directory as a migration source, so the raw FAT volume matters
for this check.

The stock Omega EFI backend at `f9741def776` can read IA32_PAT. A minimal
physical entry that returns the result of the following read fails with
`MSR read selector has no target-defined architectural footprint`.

```omega
let selector: u32 = 0x2ff;
mutable bits: u64 = 0;
asm { rdmsr bits, selector }
```

Changing only the selector to `0x277` produced an EFI image.


### Firmware cache attributes in the kernel boot record

The EFI kernel queries PI DXE GetMemorySpaceMap before acquiring its final
UEFI memory map. It copies up to sixteen UC MMIO ranges into the checksummed
boot record and releases the firmware allocation. After switching to its
own page tables, the kernel checks the entire selected register page against
these ranges. The dedicated EDU profile requires the cache-range witness
and the five shared IPC phases.

On q35, moving EDU to 18.0 produced both the supervisor translation and UC
MMIO witnesses. With EDU absent, the shared IPC guest returned zero and
device verification failed. Firmware-reported attributes and the CPU PAT/MTRR
observations above were collected independently. [Boot record](../../../architecture/kernel/boot.md#retained-boot-record)

### Live hardware MTRR and PAT UC check in the kernel

With architectural MTRR MSR read footprints in Omega
([#14105](https://github.com/CathedralOS/Omega/pull/14105)) and full placed
handler padding verification
([#14797](https://github.com/CathedralOS/Omega/pull/14797)), the UEFI kernel
now reads `IA32_MTRRCAP` (`0xfe`), `IA32_MTRR_DEF_TYPE` (`0x2ff`), variable
MTRR pairs (`0x200..=0x213`), and `IA32_PAT` (`0x277`) directly via `rdmsr`
after switching to its W^X CR3. It combines the leaf's PAT index (`PWT`, `PCD`,
and 4 KiB/huge-page `PAT`) with the hardware MTRR type through
`mtrr::effective_uncacheable_page` (Intel SDM Vol. 3A Table 11-7), failing
closed on WC overrides, reserved PAT encodings, or out-of-range MTRR counts.

In `edu-window-test` on QEMU 8.2.2 q35/Haswell with OVMF and 256 MiB RAM
(EFI image SHA-256 `d363b5ab3677b5331d5ca5cac50f88a7ff526f8ae5ade01741da871459b0edcd`),
the kernel emitted all three ordered witnesses before entering the scheduler:

- `EDU supervisor translation verified`
- `EDU firmware UC MMIO handoff verified`
- `EDU hardware MTRR UC verified`

`qemu-runner --edu-protocol` now requires `EDU hardware MTRR UC verified`
before passing. `smoke` passed on the same EFI image, and `cache_checks.omg`
adds host-side positive and negative PAT/MTRR combination checks.


### Interrupt route after ExitBootServices

The following results describe the former version 5 kernel. For the current
split see [userspace routing](#kernel-translation-of-the-selected-register-page).

Before exiting boot services that kernel checked the XSDT, MADT, FADT and DSDT
and resolved the unique EDU endpoint's interrupt pin through the q35 routing
package. The checksummed version 5 boot record carries the device, function,
pin and GSI. After switching page tables the kernel reads PCI configuration
again and reports the GSI only for the matching endpoint.

Stock Omega `7cf2551d06bc` built the 433-source kernel. On QEMU 8.2.2
q35/Haswell, OVMF and 256 MiB RAM, the same EFI image
(`f7cc8c71768391770345b887ad47f4ae7da166cb96ab0a893afa71c449a2178b`)
passed six fresh boots.

| PCI configuration (hex) | Post-switch result | Workload |
| --- | --- | --- |
| EDU 19.0 | GSI 16 after the translation and both UC checks | All five IPC phases returned success |
| EDU 18.0 | GSI 20 | IPC returned zero |
| PCI test function 18.0 and EDU 18.1 | GSI 20 | IPC returned zero |
| EDU absent | No EDU route or translation reported | IPC returned zero |
| EDU 18.0 and 19.0 | No EDU route or translation reported | IPC returned zero |
| Standalone smoke | Eight timer wakes | Ring-3 syscall and fault containment passed |

The route record supplies platform metadata. The userspace EDU interrupt
milestone still requires an installed handler, a wake, register acknowledgement
and retirement of the driver's authority.

### Interrupt mode before preparing a pin route

The firmware probe snapshots the selected EDU function's 256-byte
conventional configuration space. It checks the Type 0 header, walks the
capability headers and compares the observed pin and Interrupt Disable bit
with the independently read configuration. It proceeds to the masked I/O APIC
test only when pin delivery is selected. Either MSI Enable or MSI-X Enable
selects message delivery, including when MSI-X Function Mask is set.

In a stopped QEMU 8.2.2 q35 guest, toggling EDU's MSI control from 0x80 to
0x81 and a VirtIO tablet's MSI-X control from 0x0001 to 0x8001 changed both
snapshots from pin to message delivery. Clearing PCI Interrupt Disable while
messages were enabled left message delivery selected. All 256 configuration
bytes matched the originals after restoration. The native decoder checked all
eight device snapshots and an absent slot.
[Configuration decoder](../../../../source/platform/libraries/pci/pin_interrupt.omg)

### PCI mode changes during boot

The kernel qualifies the interrupt source while firmware services are active
and reads the endpoint configuration again after installing its own page
tables. The pin must have been selected in both observations. Memory BAR
discovery and the translation and UC checks run independently of that mode.

Four fresh q35/Haswell guests booted the same 442-source kernel and shared
IPC bundle. The OVMF shell read EDU's MSI control at 19.0 offset 0x42
before starting the kernel. The transition cases stopped the vCPU after the
post-exit `Kernel entered` marker and before EDU verification, changed and
read back just the MSI enable bit, restored the PCI configuration selector,
and resumed the guest.

| MSI control on entry | MSI control after exit | Kernel result |
| --- | --- | --- |
| 0x0080 | 0x0080 | GSI 16 |
| 0x0081 | 0x0081 | Route unavailable |
| 0x0080 | 0x0081 | Route unavailable |
| 0x0081 | 0x0080 | Route unavailable |

Every guest verified hardware UC and returned zero after all five IPC
phases. Parent kernel `e471556a` still reported GSI 16 with MSI enabled
throughout or enabled after exit. These tests qualify route reporting.
Hardware interrupt delivery to the driver still needs its own guest witness.

### Inspecting the selected I/O APIC entry after exit

For the supported q35 topology, the kernel checks that the firmware UC MMIO
interval covers the full I/O APIC page at `0xfec00000`. It walks the active
CR3 for a writable, supervisor-only, execute-disabled identity translation
and checks PAT and MTRRs for effective UC. It then reads the controller ID,
version and the selected redirection entry. The EDU protocol requires the
entry to be masked, with both delivery status and remote IRR clear.

Four q35/Haswell boots completed all five IPC phases. At PCI 19.0 the kernel
reported a masked, idle entry for GSI 16. Moving EDU to 18.0 or 18.1 produced
the same observation for GSI 20. A fourth boot used an unmasked GSI 16 entry
with vector 81 and no asserted line. The kernel reported the entry unavailable.
In all four guests, QEMU independently read back the original selector (2)
and both redirection words after the workload returned. This check neither
programs the route nor grants it to a driver.

### Checking the processor mode before local APIC acknowledgement

The q35 MADT supplies a local APIC address. The running CPU's
`IA32_APIC_BASE` register identifies the enabled access mode and selected
page. Reading this register is a prerequisite for using a local xAPIC MMIO
EOI on the bootstrap processor. The standalone EFI check reads selector
`0x1b` once. It expects global enable, the bootstrap processor bit, x2APIC
disabled and the supported q35 page at `0xfee00000`. Its EFI status is zero
for that combination and EFI_UNSUPPORTED otherwise. [Mode check](../../../../tools/checks/devices/edu-register/apic-mode/main.omg) · [Register facts](../../../../source/platform/drivers/facts/pc/local_apic.omg)

```sh
omega build --target uefi_x86_64 --build-dir build/edu-apic-mode tools/checks/devices/edu-register/apic-mode/build.omg
```

Stock Omega `7cf2551d06bc` and `63ed2c66b718` both stopped during native
publication with `MSR read selector has no target-defined architectural
footprint`. Changing only the selector to `IA32_PAT` (`0x277`) produced
an EFI application on each compiler. The mode check therefore has no guest
result yet. A stopped q35 guest reported an enabled local APIC through
QEMU; the guest kernel still needs its own checked mode observation before
it can use the local EOI register. [Omega's x86-64 MSR model](https://github.com/CathedralOS/Omega/blob/63ed2c66b7180b8c4f19b6bbf70788b86c503e6d/source-rust/subsystems/compiler/psi-to-native/targets/target-x86_64/src/model_specific_state.rs)

### Retaining the EDU register view on Omega 63ed2c66b718

The stock controller kernel built with this compiler and its matching standard
library. One q35 boot finished the existing EDU IPC bundle at slot 19.0 and
reported GSI 16. A second boot passed the stock smoke verifier, including
eight timer wakes and ring-3 fault containment. The EFI image SHA-256 was
`2519609cad55ceb48234dd7e95d80810797af7a3cd9a4a218bdf4120bc342f34`.

All four small Linux programs also built and ran. They cover a selected service
with and without an explicit invocation declaration, owned state, and a callback
receiving two borrows. In the full register-lease candidate the separate
register bundle built, the hosted session passed and the 120-entry ABI check
passed. On the direct-field version the registrar retains the mediated BAR view
and RAM as separate record fields. Its timer callback reborrows both fields
before entering the device-aware session loop.

The kernel build stops at the first `--emit-psi` step in
`install_bootstrap_interrupts` with “a helper's memory accesses are
unresolved”. The nested mapping and the registrar taking the view separately
also stopped there. The register-lease guest still needs a compiler that
checks the full selected registrar and publishes an EFI image. The live
qualification then requires the ring-3 bundle to pass ID, inverted liveness,
partial acknowledgement and retirement/relaunch through the checked gate.
[Compiler change](https://github.com/CathedralOS/Omega/pull/14885) ·
[Exact direct-field candidate](https://github.com/CathedralOS/Cathedral/tree/c6edc84fffcaef54d2a6ff199f8aaddfd04e6cdb) ·
[Stock kernel control](https://github.com/CathedralOS/Cathedral/commit/2c40896f18e460beb1e632e0f74681d15b77ecea)

### EDU compiler comparison on Omega 7c4e09cba19

On Linux x86-64, the release build of [Omega 7c4e09cba19](https://github.com/CathedralOS/Omega/commit/7c4e09cba19342a2669127454f8bb2636b6c51ec)
used its own standard library. Cathedral [305c921f](https://github.com/CathedralOS/Cathedral/tree/305c921f)
passed the native register canary and the [borrowed](../../../../tools/checks/devices/edu-register/borrowed-work/main.omg)
and [owned](../../../../tools/checks/devices/edu-register/owned-work/main.omg) callback controls. The same compiler
stopped at `install_bootstrap_interrupts` on the
[direct-field candidate](https://github.com/CathedralOS/Cathedral/tree/c6edc84fffcaef54d2a6ff199f8aaddfd04e6cdb).
Running `omega --emit-psi kernel.psi --target uefi_x86_64 source/kernel/boot/uefi/build.omg`
there exited 3 with unresolved helper memory accesses at
`source/kernel/boot/uefi/lab/memory/install.omg:19`.

| UEFI build | Omega 51901d1fca68 | Omega 7c4e09cba19 |
| --- | --- | --- |
| [Mode probe](../../../../tools/checks/devices/edu-register/apic-mode/main.omg), selector 0x1b | Missing architectural footprint | Synchronization admission refused, machine 1, tag 141 |
| Same probe with selector 0x277 | EFI published | Synchronization admission refused, machine 1, tag 141 |

The PAT substitution is a compile-only comparison. With 7c4e09cba19
both selectors stop at the same stage, so this result cannot establish
support for 0x1b. The [firmware canary](../../../../tools/checks/devices/edu-register/firmware/build.omg) stops with
tag 141 at machine 64. The stock kernel stops with tag 152 at machine
0 during `--emit-psi`. Neither build reached guest execution on that
compiler. The ring-3 lease and interrupt lifecycle still require a
successful build and the live checks above.

For a stock control, Omega 51901d1fca68 built the same 305c921f kernel
sources through the Cathedral kernel builder. The EFI SHA-256 was
`9dfe9d4662f1ec27b4ef31089f1b43e1a81b81924f075780d1bde8a37845988f`.
On QEMU 10.0.13 with Debian OVMF 2025.02, the q35 smoke guest passed
`qemu-runner --verify-smoke` with W^X active, eight timer wakes, the
ring-3 syscall and fault containment. This profile has no EDU bundle.

### EDU qualification on Omega f60505df4a11

The release build of [Omega f60505df4a11](https://github.com/CathedralOS/Omega/commit/f60505df4a11e1f51311c3246654e6004d5efe21)
and its matching library passed the Linux x86-64 register, borrowed-work
and owned-work canaries. It also published the [firmware probe](../../../../tools/checks/devices/edu-register/firmware/build.omg)
from [Cathedral 76d80051](https://github.com/CathedralOS/Cathedral/tree/76d8005177ff1003c5cdde3b252fd44b18975664).
The EFI SHA-256 was
`865f30cf0062def762696974fa66d594bb3b4f3a6d485ff72c852ca5d66eae03`.

Nine cold q35/TCG boots used QEMU 10.0.13, Haswell, 256 MiB RAM and
Debian OVMF 2025.02 with fresh 4 MiB pflash state per run. The probe
emitted one GSI byte on debug port `0xe9` for each accepted endpoint.
Use the firmware command above with `-debugcon file:gsi.bin` and capture
the QEMU exit status. PCI addresses below are hexadecimal.

| EDU placement | CPUs | QEMU exit | GSI |
| --- | ---: | ---: | ---: |
| 01.0 | 1 | 67 | 21 |
| 02.0 | 1 | 69 | 22 |
| 03.0 | 1 | 71 | 23 |
| 02.1 with pci-testdev at 02.0 | 1 | 133 | 22 |
| 18.0 | 1 | 113 | 20 |
| 19.0 | 1 | 115 | 16 |
| 01.0 | 2 | 67 | 21 |
| Absent | 1 | 33 | None |
| 01.0 and 02.0 | 1 | 39 | None |

The [mode probe](../../../../tools/checks/devices/edu-register/apic-mode/main.omg) now reaches native publication.
The `IA32_APIC_BASE` selector still has no target-defined architectural
footprint. Changing only `0x1b` to `0x277` produced an EFI image. This
compile-only PAT control cannot establish the running CPU's APIC mode.

The kernel checks used the same `--emit-psi` command as the preceding
comparison. The stock kernel exited 1 during synchronization admission
(machine 0, tag 152). The [direct-field candidate](https://github.com/CathedralOS/Cathedral/tree/c6edc84fffcaef54d2a6ff199f8aaddfd04e6cdb)
exited 3. The checker could not resolve a helper's memory accesses in
`install_bootstrap_interrupts` at `source/kernel/boot/uefi/lab/memory/install.omg:19`.
Neither kernel produced an EFI image on this compiler. The nine boots
exercise the firmware phase only. Interrupt delivery, partial acknowledgement,
waiter cancellation and regrant still need the dedicated ring-3 guest.

### EDU register liveness after ExitBootServices

The [root table limit checks](../../../../tools/checks/devices/edu-register/tables/root_bounds.omg) cover the last complete
RSDT and XSDT entries in a 4096-byte copy. After simplifying those reads
and the EDU device scan, the Omega 51901d1fca68 kernel passed both the
stock smoke verifier and the [EDU window profile](../../../../tools/boot/profiles/edu-window.json)
on QEMU 10.0.13, q35, one Haswell CPU under TCG, 256 MiB and OVMF 2025.02.
The same bundle ran before and after the change with EDU at 19.0.
The six ordered EDU observations and all five IPC phases matched, including
restored liveness, GSI 16 and a zero program exit.

| Artifact | SHA-256 |
| --- | --- |
| Revised EFI | `5f24e2a5e8e44fa69acf717b14b6009a2fb10bb5cd7e481949c24585beb5e05e` |
| EDU window bundle | `eab2e6aed13bddc4763bab60048d5f87ab4db1ba0628f1bc1b5df626f4e4973d` |

In the dedicated EDU profile, the kernel checks the active supervisor page
translation, firmware UC range, hardware MTRRs and PAT, and the selected
I/O APIC entry before using the first BAR page. It rereads the PCI ID, BAR0,
command and interrupt status. With a matching identity, bus mastering clear
and no pending interrupt, it temporarily enables memory decoding and masks
INTx using the low PCI command word.

The kernel samples identification and interrupt status through four-byte
read grants. For a recognized, idle EDU it writes the observed liveness value
back to the same register and checks that the device returns its complement.
A second write restores the original reading. The kernel reads back both
liveness and the restored PCI command before reporting
`EDU register liveness restored`. The operation leaves the device's interrupt
status and the I/O APIC redirection words intact.

In five q35 boots the stopped-guest observer set a nondefault liveness value
before the kernel qualified the device, then verified that value, BAR0, the
command word, IRQ status and both redirection words after eight timer wakes.
Slot 19.0, slot 18.0 and function 18.1 passed. With pending IRQ bits 0x21
the kernel reported liveness unavailable and preserved both reasons. With an
occupied redirection entry it skipped the register check.
[Register access](../../../../source/kernel/boot/uefi/lab/memory/mapping/edu_liveness.omg)

The same stock shared IPC bundle intermittently timed out after its phase 3
marker on the controller-only kernel and on the liveness kernel. Both also
completed all five IPC phases with the EDU at 19.0 and 18.1. A duplicate-device
boot timed out while skipping EDU qualification, then completed on a rerun
with the identical firmware and bundle. A diagnostic bundle reached phase 4
peer introduction before one timeout. A subsequent trace showed the initiator
had already sent its shared page on the direct channel. The broker received
`BUSY` when it tried to move the occupied receiver to the responder. The
broker now waits for the responder to confirm endpoint receipt before giving
the initiator its sender. Both peers still exchange data directly.
[Peer introduction](../../../../source/distribution/lab/shared_ipc/process/coordination_lab.omg)

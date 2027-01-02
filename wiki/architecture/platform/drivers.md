# Hardware adapters

[Platform guide](index.md) · [Specification](../../spec/README.md)

## Driver ownership

[Source](../../../source/platform/drivers/)

**Scope.** Userspace, capability-confined device programs — structurally just
programs that hold device capabilities. Organized by class.

`drivers/facts/` is different in kind: **pure hardware description data**
(register maps, descriptor layouts, quirk tables) holding **zero capabilities** —
transcribed from primary specs or licensed upstream representations, reviewable
without hardware authority, and testable without hardware. Licensed derivatives
retain source mapping and notices in `PORT.md` under the
[porting policy](../prior_art_and_hardware_facts.md). A driver turns those facts into a stated MMIO/port layout plan with
access classes; the facts themselves reach nothing.

**Depends on.** `contracts/`, `foundation/`, `libraries/`, and `drivers/facts/`.
Never `core/`'s internals. A fact package depends on nothing.

**Non-goals.** No ambient hardware access — a driver reaches a device only
through a granted capability; a fact file is data and reaches nothing. Drivers
are **count-budgeted**: virtio/simulated devices plus one exemplary real driver
per class first; broad hardware support is a deliberate later purchase, never an
ambient accretion.

**Status (2026-07-24).** In-progress hardware transcription:
`facts/uart_16550` for serial; `facts/x86_exception_vectors` for the complete
pre-timer exception floor and its error-code delivery categories, with optional
AMD slots still requiring a selected CPU profile; `facts/x86_idt_gate` for the
compiler-validated 16-byte gate layout and symbolic entry fragmentation;
`facts/x86_page_table_entry` for the compiler-validated packed 64-bit paging
entry under the architectural 52-bit physical-address envelope;
`facts/x86_interrupt_stacks` for the single-source IST/analysis-class
assignment; `facts/pic_8259` plus `facts/pit_8254` for the first timer path; and
`facts/local_apic` for the xAPIC/x2APIC one-shot timer and acknowledgement
encodings used by the production timer path.
These files grant no hardware authority and are not driver programs or
interrupt providers.

## USB boot keyboard

The [configuration check](../../../source/platform/drivers/usb-hid/configuration.omg)
selects a single boot keyboard interface. The [decoder](../../../source/platform/drivers/usb-hid/keyboard.omg)
compares eight-byte reports by key membership. A shuffled report generates
no repeats. A malformed report or rollover cancels held keys and requires a
fresh all-up report. A controller owner must reset this state on loss and
disconnect. The decoder has no device or seat capabilities. The
[QEMU replay](../../tools/checks/devices/usb-keyboard.md) covers a captured
keyboard through Notes. The [controller check](../../tools/checks/devices/usb-keyboard.md#drive-the-controller-directly)
also runs a live QEMU device under a dedicated test owner. It uses the
[transfer encoder](../../../source/platform/drivers/xhci/trb.omg) and
[event cursor](../../../source/platform/drivers/xhci/events.omg). Kernel
controller admission and trusted-seat routing remain open.

## UART access boundaries and behavior reconciliation

[Source](../../../source/platform/drivers/uart_16550/)

This audit translates pure work requests. It supplies no UART device object,
port-I/O executor, MMIO pointer wrapper, or capability constructor.

### PortIo read/write

`backend/pio.rs::_read_register` and `_write_register` require a granted x86
port range, byte-width input/output operations, and exclusive protocol ownership
across DLAB bank changes. A valid number is not a grant. Cathedral's existing
`source/kernel/boot/uefi/firmware/ownership/ownership.omg` explicitly reaches `PortIo`; the audited
request data does not replace or expand that authority. Eight consecutive ports
fit only when base<=65528. Addition to a validated base must retain that bound.

### MMIO read/write

`backend/mmio.rs` requires valid mapped device backing, exclusive custody for
side-effecting register reads/writes, byte access width, alignment and ordering
appropriate to the admitted target. A numeric base and stride do not establish
an `Extent`, reference or volatile view. The upstream AArch64 ldrb/strb workaround
and host volatile operations remain explicit platform binding work; no unchecked
cast is translated. The pure x64 constructor predicate additionally rejects zero,
which Rust excludes through `NonNull`. It preserves upstream acceptance of power
of two strides through128; individual operations separately reject `index*stride`
above255, matching the pin's checked-u8 offset failure. Thus stride64 or128 can
construct geometry but cannot access all eight registers through that backend.

### Register observations

`register_read`, `receive_byte`, `transmit_byte`, `divisor_step`, `dump_step`,
and `send_probe` describe accesses only. A read may consume a byte or clear an
interrupt/error; it cannot be duplicated, prefetched or reordered as a pure
getter. LSR reads clear line/error flags, MSR reads clear change indicators,
and IIR reads can acknowledge THRE. Reading THRE differs from TEMT: send capacity
uses bit5; initialization waits for bit6. DLAB aliases DATA/IER with DLL/DLM.
`divisor_step` restores the exact old LCR, including an already-set DLAB.

### Initialization and presence

`init_step` preserves scratch tests42/115, LCR/IER disable, DLAB selection,
divisor low/high writes, LCR format, FIFO reset/enable, MCR11, TEMT polling,
LSR/MSR acknowledgement and final IER installation. `action_response` separates
advance, retry and scratch mismatch. The caller calculates and validates the
configuration/divisor first. Upstream calculates after selecting DLAB and can
leave that bit set when invalid baud returns early. Prevalidation is an explicit
pure planning deviation, not a silent rewrite of the existing boot driver.

The pin's optional prescaler enters arithmetic but init never writes PSD.
That behavior is retained. PSD is an extension of the cited IP core, not
standard16550 functionality. Initializing/flushing FIFOs can discard data;
a future executor must establish a suitable connection lifecycle first.

### Streaming and exact I/O

`ready_to_receive`, `ready_to_send`, `check_connected`, `send_count` and the
register requests describe nonblocking transfer decisions. Read LSR first; read
MCR only when CTS checking and transmit capacity require it; read MSR only
outside loopback. CTS need not be asserted when checking is disabled. Connection
checks require DSR then CTS, deliberately not CD as in the pin. FIFO bursts are
at most16 bytes; non-FIFO bursts are at mostone. `try_send_byte` preserves the
pin's collapse of every zero-byte send into NoCapacity, including CTS rejection.

`receive_bytes` repeats one readiness/data pair until the buffer is full or
readiness fails. `send_bytes` polls once then emits the selected bounded burst.
Their exact variants and embedded-io read/write repeat with updated remaining
buffer ranges; upstream can spin indefinitely. This audit omits those live
loops rather than invent a completion guarantee. A Cathedral executor must use
an explicit work budget/cancellation outcome and maintain exclusive buffer and
UART custody; existing boot already bounds polls at1000000. embedded-io flush
is an upstream no-op, not proof that the transmitter drained.

### Loopback and TTY

Upstream loopback temporarily selects MCR16, resets FIFOs, drains stale input,
round-trips byte66 and bytes `hello world!1337`, then restores old MCR on success.
Early errors can skip restoration, and receive loops can wait forever. These
live hardware tests remain deliberately unexecuted; their protocol is audited
here without claiming a safe integrated executor. `tty_byte` preserves pure
backspace/delete ->[8,32,8], LF ->[13,10], and literal byte behavior. TTY
constructors perform initialization and loopback and therefore remain integration
operations. Rust formatting/Error/Send/Sync trait plumbing is not a Cathedral
capability or concurrency proof; error payloads are retained separately as data.

## PCI facts and pure plans

[Source](../../../source/platform/libraries/pci/)

This package owns configuration byte decoding, BDF values, standard header and
register facts, BAR arithmetic, bounded capability traversal, MSI/MSI-X facts,
and finite configuration operation plans. Its only inputs are supplied values
and snapshots. It has no service reach, allocator, MMIO, port I/O, interrupt
binding, firmware calls, or authority-bearing references.

A driver or kernel resource owner must acquire configuration access and bind
operations to a specific BDF with width, lifetime, serialization, and completion
semantics. These remain outside this library. A plan is data and cannot discharge
those obligations. Reserved/unknown register values remain observable in raw
facts; an `ok` flag reports only the validation described beside that helper.

## CHARTER — VirtIO protocol library

[Source](../../../source/platform/libraries/virtio/)

Reusable, pure VirtIO facts, byte transformations, queue arithmetic, and bounded
validation. A descriptor address, register offset, allocation request, or feature
selection is data. It conveys no right to access memory or a device.

The package owns neither DMA nor mappings, discovery, interrupts, queue activation,
volatile access, allocation, barriers, or concurrency. Those require separately
named owner interfaces. There is no production import. `PORT.md` records the exact
pinned-source coverage and distinguishes semantic tests from physical ABI evidence.


## Modern VirtIO block

[Userspace driver](../../../source/platform/drivers/virtio-blk/disk.omg) ·
[Register contract](../../../source/platform/drivers/facts/pc/virtio_block.omg) ·
[Kernel transport](../kernel/runtime.md) ·
[Volume fixture](../../../tools/boot/profiles/virtio-volume.json)

The fixture assigns device 4 to one child. It has no ATA grant. Its supervisor
has neither grant. The kernel requires a unique modern `1af4:1042` endpoint on
the root bus. The driver opens the lease, reads the capacity and requests
single-sector transfers or flushes. The first version supports writable media
with flush support, a stable capacity at open, queue zero and 512-byte sectors.
The disk must remain attached and keep that geometry for the lease.

| Offset | Read | Write |
| --- | --- | --- |
| 0 | Completion status, 1 pending or 0 ready | Open, read, write or flush |
| 1–8 | Capacity in sectors | Little-endian sector number |
| 16–527 | Sector bytes | Sector bytes |

The kernel owns one reserved page for the split ring, header, status, bounce
buffer and private bookkeeping. Only the header, status and sector buffer
appear in descriptor chains. A flush omits the data descriptor. The kernel
checks the sector independently and publishes one chain. Staging stays locked
until a status read validates the used index, descriptor ID, length and status.
The driver yields between polls and returns an I/O error after 4,096 yields.
An outstanding request keeps staging locked, even when the driver times out.
An invalid completion closes the aperture. The page remains reserved.
Reopening requires a confirmed reset and clears the page. No application
supplies DMA addresses. The controller must honor the VirtIO protocol.

This is a polled reference path. Per-byte staging and repeated PCI discovery
are expensive. The standard desktop still uses ATA. Run
`omega build --compare-tests --build-dir build/checks/block source/platform/drivers/virtio-blk/build.omg`
for the [protocol tests](../../../source/platform/drivers/virtio-blk/protocol_test.omg).
The [boot harness](../../tools/boot/harness.md) runs the same
[volume probe](../../../source/distribution/lab/volume/process/probe.omg)
under `virtio-volume-test` and `volume-test`. The [lease test](../../../source/distribution/lab/volume/process/lease_test.omg) bypasses the driver’s range check to verify kernel refusal of an out-of-range sector, a second command and buffer access before consuming completion. It also exercises reset with an outstanding request.

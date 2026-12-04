# Kernel machine boundary

The [program isolation contract](../../../wiki/spec/execution/isolation.md) keeps
isolated programs in separate hardware address spaces. Single-address-space PCC admission
is off the current roadmap, and future CHERI support would need a separate design.
Translation optimizations never relax this boundary or skip their own validation.

[lib.rs](lib.rs) defines the public machine interface, and [isa/isa.rs](isa/isa.rs) picks
the CPU backend at compile time. Core calls that backend directly while keeping saved
registers and entry assembly CPU-specific. [events.rs](events.rs) defines common
switch/fault outcomes, and [memory/memory.rs](memory/memory.rs) defines frame ownership
and mapping requests. These are internal Rust interfaces, not a userspace ABI.

The tree separates CPU architecture from board hardware:

```text
arch/
  lib.rs                 Explicit interface consumed by core and boot
  isa/isa.rs             Compile-time CPU selection
    x86/                 Instructions shared by the x86 family
    x86_64/x86_64.rs      Paging, contexts and interrupt entry
    aarch64/aarch64.rs    EL1/EL0 translation and exception entry
  board/board.rs         Concrete device availability and access
    pc/pc.rs             PC controllers and diagnostic UART window
    virt/virt.rs         QEMU virt physical map and controllers
  memory/memory.rs        Shared frame custody and mapping vocabulary
  events.rs              Shared switch/fault vocabulary
```

`mod.rs` files hold only Rust module wiring. The x86 context module lives at
[context/context.rs](isa/x86_64/context/context.rs), with register layout and initial
contexts in `state.rs`.

## Follow an operation

- Process admission runs through the shared
  [address-space owner](../core/user_tasks/address_space/address_space.rs). Core checks
  the image, tracks allocations, loads and zeroes pages, validates user copies, and frees
  backing. The `UserMappings` backend installs translations, updates permissions, and
  publishes executable code: [x86-64](isa/x86_64/user/memory/memory.rs) or
  [ARM64](isa/aarch64/user/mappings.rs).
- Execution enters the selected context backend. Assembly restores the kernel root before
  calling core and loads the next task's root on return. Saved CPU registers stay opaque
  to the scheduler.
- Granted device syscalls enter
  [core device dispatch](../core/user_tasks/syscalls/devices/devices.rs). Core checks
  permissions, buffers, and blocking state, then calls the
  [board adapter](board/board.rs). PC adapters validate ATA/PS2 commands before touching
  ports; userspace drivers own device protocols and service logic.
- Board setup lives in [PC](board/pc/pc.rs) or [QEMU virt](board/virt/virt.rs). QEMU
  virt defines fixed RAM/MMIO regions, PL011, and GICv2. CPU backends handle page-table
  encoding, architectural timers, and exception return. IRQ dispatch acknowledges the
  board controller after saving registers and restoring the kernel root. Boot reads the
  PC UART window from the board; QEMU exit devices and semihosting also live in `board/`.

## Kernel image protection

The [memory protection guide](memory/README.md) traces loaded-image permissions from UEFI
into each ISA. Both backends protect kernel code and read-only data, mark mutable memory
and physical aliases non-executable, and keep those permissions in user roots. It also
documents the bootstrap window, fault probes, and remaining privileged access.

## Ownership contract

`FrameSource` supplies exclusive, aligned RAM with a writable kernel alias.
`UserMappings` allocates page tables from it but never frees frames. Core's ledger tracks
even partial builds and frees frames only after the root is inactive and cannot run
again. Page-object backing is borrowed separately and stays pinned until every mapping is
removed. Runtime mapping edits use pre-reserved tables; checked copies consult the live
backing and permission ledger. These unsafe rules assume a single CPU with interrupts
masked and no concurrent execution, not SMP synchronization.

Contiguous page-object sealing and unmapping call `seal_pages` and `unmap_pages` in
[x86 regions](isa/x86_64/user/memory/regions.rs) or
[ARM64 regions](isa/aarch64/user/regions.rs). Each backend walks once per leaf table,
updates only the target entries, and stops at the table boundary; core updates its ledger
in one pass. A 128-page object takes at most two hierarchy walks instead of 128, though
leaf writes still scale with page count. These calls allocate nothing, keep all tables
and backing, and run atomically while the root is inactive; the next root switch
synchronizes translations. Runtime installation calls `map_pages`, which validates every
backing address, ancestor, and leaf before a second pass writes entries (two or four
walks for a max-size object). On failure, nothing changes and no rollback is needed. Core
reserves ledger space beforehand and appends entries only on success. Admission reserves
x86 parent tables with user/write bits using a temporary scratch leaf removed before
publication, so runtime mapping never widens parents or allocates tables. Single-page
helpers remain for admission and devices.

The [x86 table test](isa/x86_64/user/memory/regions_test.rs) builds tables via the x86
crate and translates results independently, verifying physical addresses, RO/NX flags,
removal, and untouched neighbors across PT, PD, and PDPT boundaries. The
[real-frame fixture](../core/user_tasks/memory/rollback.rs) tests sealing and unmapping
in every guarded slot on both CPUs with full cleanup. Host tests snapshot tables across
every collision, missing table, restrictive parent, huge-page conflict, and bad frame.
The [refusal/retry proof](../core/user_tasks/address_space/regions_test.rs) injects every
occupied leaf across a two-table max-size range, verifies no ledger changes on refusal,
clears only that leaf, retries cleanly, and rejects an invalid final backing address.

Root allocation and supervisor mapping are separate steps. Core picks a work budget and
holds the private space between steps while `UserMappings::prepare_kernel` installs
entry mappings. On x86, [creation](isa/x86_64/user/memory/creation.rs) copies a bounded
batch of global leaves from the boot tree, keeping only owned range/cursor values; the
root cannot run until finished. ARM64 borrows its supervisor branch immediately with no
per-leaf work. Every table frame, including partial batches, stays in core's rollback
ledger. Initial admission runs synchronously; live launches yield between steps with no
table or session borrows held.

Framebuffer mapping shares this lifetime. Core's
[framebuffer coordinator](../core/user_tasks/address_space/framebuffer.rs) sets the page
batch and offset; the x86 [device backend](isa/x86_64/user/memory/device.rs) validates
each slice in the reserved aperture with user RW/NX and uncached PAT flags, dropping its
mapper on return. Only page-table RAM enters the owned ledger; device backing stays out
of the RAM copy ledger. ARM64 rejects framebuffer grants and has no display backend.

Board selection follows the CPU target: x86-64 uses PC, ARM64 uses QEMU virt. `devices()`
reports no PS2/ATA adapters on virt, so composition rejects those grants. Supporting a
second board per CPU will need explicit board selection without duplicating core code.
This split does not imply device discovery, generic MMIO/IRQ grants, or backend parity.

Trusted kernel threads share the core scheduler and lifecycle on both ISAs. Each backend
builds initial contexts and maps/frees guarded stacks;
[the shared lab](../boot/uefi/lab/kernel_tasks/kernel_tasks.rs) tests preemption, dynamic
spawn, and rollback. Register probes stay in the lab with no test exports in the
production context interface. Kernel-task and user-task sessions remain separate rather
than sharing one run queue.

See the [ARM64 guide](isa/aarch64/README.md) for its proof and limits. Framebuffer
mapping and the graphical desktop remain x86-64. ARM64 reports exhausted kernel and
interrupt stacks from a separate fault stack, without recovering from stack overflow.

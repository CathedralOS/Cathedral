# Repository layout

**Adopted 2026-10-09.** Cathedral is one monorepo containing its kernel, shared
platform, and one built-in distribution. [ADR 0002](../decisions/0002-kernel-platform-distribution.md)
supersedes ADR 0001's flat grouping. `source/` contains Omega target code;
`source-rs/` mirrors the same boundaries for the executable Rust lab.

## The tree

```text
Cathedral/
  source/                  Omega implementation: everything that ships
    kernel/
      contracts/           Public kernel ABI (implemented in Rust lab)
      boot/                Firmware entry and handoff
      core/                Scheduling, memory, capabilities, IPC, admission
      arch/                CPU mechanisms and privileged board adapters
    platform/
      contracts/           Public service protocols (implemented in Rust lab)
      services/            Shared system services (planned)
      drivers/             Device programs and pure hardware facts
      libraries/           Reusable algorithms, protocol clients and ports
    contracts/             Legacy Omega external UEFI declarations
    foundation/            Kernel-safe shared primitives (planned)
    distribution/          Cathedral's one built-in distribution
      profile.json         Boot composition consumed by the host harness
      shell/               Desktop experience (planned)
      settings/            User-facing configuration (planned)
      applications/        Bundled apps; Colors, Notes and chooser run in Rust OS
      libraries/           Distribution UI components, native backend and fonts
  source-rs/               Rust lab with the same ownership boundaries
  tools/                   Host builds, image assembly, checks and simulators
  wiki/                    Contracts, architecture, rationale and decisions
```

Directories only appear once they hold real code. `distribution/` exists today
because the boot harness reads its profile; we do not create empty placeholder
desktop packages. Both implementations keep shared kernel policy in
`kernel/core`, CPU mechanisms in `kernel/arch/isa`, and privileged board
adapters in `kernel/arch/board`. Omega's pure hardware facts live in
`platform/drivers/facts`, and the architecture package imports them.

There is one `distribution/`, with no multi-distro registry or plugin framework.
A fork replaces it while keeping the kernel and platform contracts. Defaults,
bundled apps, and workflows belong there. Host tools pack those choices into
images; the choices themselves live with target source.

## Responsibilities

`kernel/` owns privileged code, including the firmware handoff. `kernel/core`
stays firmware-neutral, `kernel/boot` adapts firmware, and `kernel/arch` owns
CPU mechanisms and board adapters. In the Rust lab, `arch/board` owns concrete
controllers and fixed board addresses; `arch/isa` owns CPU translation and
context switching; `core/user_tasks/address_space` owns process memory layout,
frame lifetimes, and checked copies, while CPU backends encode page tables and
saved contexts. Moving files does not split the binary: the Rust UEFI executable
still wires entry and post-firmware startup through a small `main.rs`.

The kernel can boot without the shared platform. In the Rust lab, normal boot
can admit a host-supplied initial program with bounded launch rights.
`distribution/desktop` decides when to start and call platform providers. The
profile picks executables; the kernel enforces their grants. Full bring-up labs
live under `kernel/boot/uefi/lab` and compile only in smoke builds. The bounded
launcher allows up to seven approved child slots and can lend those launch
grants recursively when admitting children; it is not yet a general service
graph or admission protocol. The built-in distribution starts display, input,
storage, and apps; separate lab profiles test other graphs.

`platform/` is the shared OS base outside the kernel: display and capture,
normalized input, audio, clipboard, accessibility, storage, networking, and
service lifecycle. Most of these services are still unbuilt. Stable interfaces,
shared implementations, and conformance tests belong here so a desktop profile
can rely on common interfaces regardless of shell.

`distribution/` owns look and feel, interaction design, defaults, and bundled
apps. `libraries/omega-ui/` holds the checked-in Omega UI source and native
backend; the Rust mirror holds the reusable app-facing adapter. UI builds use
this source directly rather than a sibling repo or a platform-to-distribution
edge. UI development, font generation, and capture scripts live in
`tools/omega-ui/`, with build outputs in the gitignored `build/omega-ui/`.

Chooser, Background, Colors, and Notes live in
`source/distribution/applications/` as standalone Omega processes. Each entry
picks its own coordinator; the common Omega runtime handles IPC and attachment
management, while the app owns behavior, storage schemas, and rendering. Their
Rust hosts remain as comparison and mechanism-test fixtures. The chooser's
separate pure policy export stays only for decision tests and Rust fault probes;
ordinary F5 runs it directly in Omega. See the
[chooser boundary](../../source/distribution/applications/chooser/README.md).

The Rust stock matrix is also a distribution program. `distribution/matrix/`
owns its launcher and app roles, saved desktop configuration, child control
router, and recovery rules. Its pieces are moving to Omega one by one:
- Saved config validation and placement run the shared
  [Omega configuration](../../source/distribution/matrix/service/children/configuration/README.md),
  which the chooser also calls.
- Close/loss aggregation and wait/refuse/stop choices run
  [Omega lifecycle policy](../../source/distribution/matrix/service/children/control/README.md).
- Bounded launcher retries and the ticketed read/wait/admit flow run
  [Omega recovery policy](../../source/distribution/matrix/service/children/recovery/README.md).
- Picker and background retry budgets run
  [Omega startup policy](../../source/distribution/matrix/service/children/startup/README.md).
- Stored-program launch order and rollback run
  [Omega launch workflow](../../source/distribution/matrix/service/children/launch/README.md).
- Instance lists, selection, fallback, switching, cancellation, and restore run
  [Omega workspace workflow](../../source/distribution/matrix/service/children/workspace/README.md).
- Read and binding calls yield so a newly admitted child can wait for
  publication while siblings keep using their scoped services.
- [Realm setup](../../source/distribution/matrix/service/children/startup/realm/README.md)
  runs Omega discovery, config, picker, and background setup over host
  resources.
- [Stock resource offers and profile ceilings](../../source/distribution/matrix/service/children/launch/resources/README.md),
  live-layout plans, and stock service offers run in Omega while the host
  allocates disjoint ranges and reserves kernel grants. The shared
  [image scanner, record decoder and service matcher](../../source/platform/contracts/imports/README.md)
  live in platform contracts with no distribution dependency.

Authenticated IPC, stale reply draining, mapped-byte access, live-grant
checks, and task reclamation stay in Rust for now. The Rust data model also
stays for installer tools and independent conformance checks. Its extension
contract lives in `distribution/matrix/contracts/`; other distributions do not
need to implement it. Meanwhile, `platform/libraries/matrix/` provides reusable
local authority, input, geometry, surface, storage-scope, and task state with
caller-chosen child limits, without imposing a launcher, desktop strip, or
saved config.

The stock program's [Omega session](../../source/distribution/matrix/service/README.md)
orders progress, work priority, and event dispatch through a Rust resource host.
Its [Omega request router](../../source/distribution/matrix/service/requests/README.md)
picks operations from authenticated connections and defines owner updates.
Omega also chooses child-control actions, launch targets, and launch roles,
while the Rust host holds live capabilities, pending replies, and world state.
The [standalone Omega stock matrix](../../source/distribution/matrix/process/README.md)
is taking over that host piece by piece; the desktop supervisor already admits
it at the display root, and F5 keeps the Rust host until it reaches parity.

The shared Omega [process runtime](../../source/platform/libraries/user-runtime/README.md)
provides independent service connections, async accept, sealed request backing,
exact reply tickets, and multiplexed parking. Providers pick their own client
limits and dispatch rules; the runtime imports no stock matrix code. The
standalone [Omega matrix program](../../source/distribution/lab/matrix-composition/README.md)
uses this runtime and [World](../../source/platform/libraries/matrix/world/README.md)
under `platform/libraries/matrix/world/` to run three local peers without stock
distribution imports. The Omega proof also accepts a parent broker and narrows
its view and input to three peers (its synchronous upstream refresh tests the
boundary, not the desktop loop). Child connection setup, spawn, and rollback
are shared via `platform/libraries/user-runtime/matrix/admission/` in Rust and
`admission/` and `task/` in the Omega runtime; each program keeps its own code,
budget, placement, and recovery policy. The Omega server can also return an
endpoint or wait right in a reply to keep offers intact. Surfaces, producers,
and the input directory are not ported to Omega yet, so the stock matrix still
uses its Rust host. Scoped service acquisition lives in platform contracts and
runtime; the stock owner resolves declarations and picks per-child offers, while
the kernel passes endpoints without knowing service names.

Capture pickers, settings screens, and desktop controls call platform contracts.
Trusted platform owners still enforce authority, protected surfaces, visibility,
and the operator's recovery and revoke path. Styling a prompt never bypasses
its security checks.

The [compositor chapter](../design/part_6_human_surface/00_windowing_and_compositor.md)
describes an older permanent-stock-chrome design. Its trusted recovery rule
still stands, but everyday desktop code now lives in `distribution/`. This
layout does not finalize the future compositor protocol.

## The dependency law

```text
distribution       -> platform packages, kernel/contracts, foundation
platform           -> platform packages, kernel/contracts, foundation
kernel/core        -> kernel/arch, kernel/contracts, foundation, pure hardware facts
kernel/arch        -> kernel/contracts, foundation, pure hardware facts
kernel/boot        -> kernel packages, foundation, selected pure firmware parsers
kernel/contracts   -> foundation only; no implementation packages
platform/contracts -> kernel/contracts, foundation; no implementation packages
foundation         -> no implementation packages
```

- Kernel and platform never depend on distribution code.
- Platform and distribution may import `kernel/contracts`, never kernel
  implementations. Importing public definitions does not link the kernel into
  an app; operations and capabilities are passed explicitly.
- The kernel never imports platform service protocols. Display geometry belongs
  to the kernel framebuffer boundary; drawing belongs to the platform display
  protocol.
- A contract package never imports its provider. Nesting it under its owner
  shows responsibility, not a dependency on that owner's binary.
- Distribution extension contracts may depend on public platform and kernel
  contracts, never on implementations. Platform and kernel never import
  distribution extensions. The layout checker enforces this for the stock
  matrix.
- Profiles name the kernel entry as build data, not a userspace import.
- The Rust profile also names a separately compiled distribution ELF. Host
  tools pass its bytes to boot, and the kernel loader maps them through the
  user boundary without importing distro code.
- Pure hardware facts are an explicit kernel dependency on
  `platform/drivers/facts`; they carry no authority and import no kernel code.
- The Omega UEFI ACPI adapter imports the pure ACPI table and q35 routing
  packages. Boot owns the firmware session and physical reads. The parser
  receives a copy of the DSDT and returns a GSI for an enumerated PCI pin.
  [UEFI adapter](../../source/kernel/boot/uefi/firmware/acpi/q35_irq.omg)
- Rust boot links the platform UART for early diagnostics. The layout checker
  allows this exact exception. The UART does not depend on the kernel — boot
  passes in port read/write hooks — though it stays privileged until driver
  isolation arrives.
- Omega's boot-to-core extent-provider edge is a boot wiring dependency, not
  license for userspace to import core.

Run `omega run --psi-work-budget 100000000 tools/source-layout/build.omg -- --root /` to check source roots, boot profiles,
Omega package paths, and Rust workspace edges. Passing it checks dependencies,
not runtime isolation or capability safety.

## Trust, ownership and provenance

Folders show who maintains code, not what privilege it has. Some platform
services mint authority and belong to the [enumerated TCB](tcb.md); moving them
out of the kernel does not remove them from the audit surface. The Rust lab now
runs probes and a separately compiled distribution binary in private ring-3
address spaces, while boot, core, and the bootstrap UART stay privileged. A
folder boundary by itself provides no isolation.

Cross-component contracts live with the subsystem that defines them. In Rust,
`kernel/contracts` owns the syscall ABI, page capabilities, and framebuffer
record. `platform/contracts` owns display, compositor, input, matrix, and
catalog protocols independently of their servers. Distribution coordination stays
in `distribution/`. Marking a package as a contract names a boundary; it does
not freeze an experimental ABI.

Internal structs and library traits do not belong in public OS protocols. The
boot memory inventory belongs in `kernel/core/memory/inventory.rs` (firmware
fills it, core validates it). The synchronous block `Device` trait belongs in
`platform/libraries/block-device`, shared by drivers and storage adapters.
Neither needs a universal contracts crate.

Rust's old top-level contracts crate is retired. Omega's `source/contracts/uefi`
stays where it is to preserve port history; do not treat it as a pattern for
collecting new kernel or platform protocols in one root. Private protocols,
manifests, proofs, migrations, and tests stay with their owners. `foundation/`
holds small kernel-safe primitives with no ambient authority. Entry files follow
[discoverability architecture](discoverability.md): show real sequencing at
one level, with clear paths into the next owners.

Ports live with their target owner alongside `PORT.md`, symbol maps, tests, and
notices. Studied repos stay gitignored in `reference_code/`; untypeable ports
stay out of production builds. See [porting policy](prior_art_and_hardware_facts.md).

Translated Omega bodies stay byte-identical across directory moves; only build
manifests and tools update paths. Old verification receipts record the exact
inputs tested then — moving files is not a new test run, so do not overwrite
recorded digests with new hashes. Original path comments in unchanged Omega
files stay as history.

Unit tests live next to their code; host canaries and boot scripts live in
`tools/`. The Rust smoke boot tests memory reclamation, preemption, user-fault
isolation, and restricted ELF loading. The Omega harness picks its entry from
`source/distribution/profile.json`.

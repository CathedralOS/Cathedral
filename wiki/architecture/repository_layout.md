# Repository layout

**Adopted 2026-10-09.** Cathedral is one monorepo containing its kernel, shared
platform, and one built-in distribution. [ADR 0002](../decisions/0002-kernel-platform-distribution.md)
supersedes ADR 0001's flat grouping. The shipping OS and host tools are written
in Omega.

## The tree

```text
Cathedral/
  source/                  Omega implementation: everything that ships
    kernel/
      contracts/           Public kernel ABI
      boot/                Firmware entry and handoff
      core/                Scheduling, memory, capabilities, IPC, admission
      arch/                CPU mechanisms and privileged board adapters
    platform/
      contracts/           Public service protocols
      services/            Display, input, storage and audio
      drivers/             Device programs and pure hardware facts
      libraries/           Reusable algorithms, protocol clients and ports
    contracts/             Legacy Omega external UEFI declarations
    distribution/          Cathedral's one built-in distribution
      profile.json         Boot composition consumed by the host harness
      matrix/              Boot Matrix, installed Matrix and shared policy
      desktop/             User session, recovery UI and desktop probes
      applications/        Chooser, Notes, Colors and other installed programs
      lab/                 Test compositions
      libraries/           Distribution UI components, native backend and fonts
  tools/                   Host builds, image assembly, checks and simulators
  wiki/                    Contracts, architecture, rationale and decisions
```

## Follow a desktop boot

1. [The boot profile](../../source/distribution/profile.json) names the initial
   program and the images, links and grants available to it. The
   [kernel](../../source/kernel/boot/uefi/README.md) handles firmware handoff,
   address spaces, task lifetime, grants and IPC. Only the distribution knows
   why a particular task is a session.
2. The [Boot Matrix](../../source/distribution/matrix/boot/README.md) starts
   and supervises the platform services and the user session. Hardware access
   follows the profile's explicit grants. Boot Matrix can use a display for
   protected recovery even when the session service has failed.
3. The [user session](../../source/distribution/desktop/session/README.md)
   hosts the picker and the selected user's Matrix. Sign-in, lock and recovery
   are distribution choices. A different distribution can replace this entire
   composition or boot without a desktop.
4. The [installed Matrix](../../source/distribution/matrix/README.md) arranges
   chrome, background and apps in the view it receives. It can host another
   Matrix. Layout, launch decisions and per-child service offers belong to
   the owner at each level.

## Responsibilities

The kernel owns privileged operations. Shared mechanisms live in `kernel/core`,
CPU mechanisms in `kernel/arch/isa` and board adapters in `kernel/arch/board`.
Platform supplies services, drivers, public protocols and reusable libraries.
The [user runtime](../../source/platform/libraries/user-runtime/README.md)
handles common transport. The [display service](../../source/platform/services/display/)
composes authorized content. It has no concept of the chooser, a taskbar,
or the rule for replacing a failed session.

Reusable [World](../../source/platform/libraries/matrix/world/README.md)
and [process runtime](../../source/platform/libraries/user-runtime/README.md)
code support independent owners. The [independent Matrix lab](../../source/distribution/lab/matrix-composition/README.md)
exercises those libraries with its own peers. It does not need the installed
Matrix's [launch and recovery policies](../../source/distribution/matrix/README.md).
The runtime handles endpoints, pending replies and parking. Each owner
chooses budgets, placement and service offers within its grants.

Bundled apps own their storage schemas and rendering. The distribution
ships [Omega UI](../../source/distribution/libraries/omega-ui/) in this tree.
Font, capture and UI development tools live in [tools/omega-ui](../../tools/omega-ui/).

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
- The desktop profile names a separately compiled distribution ELF. Host
  tools pass its bytes to boot, and the kernel loader maps them through the
  user boundary without importing distro code.
- Pure hardware facts are an explicit kernel dependency on
  `platform/drivers/facts`; they carry no authority and import no kernel code.
- The [UEFI adapter](../../source/kernel/boot/uefi/firmware/acpi/q35_tables.omg)
  may import the pure ACPI table package for fixed data and snapshot validation.
  The [optional driver](../../source/platform/drivers/firmware/acpi/README.md)
  owns the AML interpreter and Q35 routing dependency. See the
  [firmware boundary](../spec/boot/firmware_compatibility.md).
- Omega's boot-to-core extent-provider edge is a boot wiring dependency, not
  license for userspace to import core.

Run `omega run --psi-work-budget 100000000 tools/source-layout/build.omg -- --root /` to check source roots, boot profiles,
and Omega package paths. Passing it checks dependencies,
not runtime isolation or capability safety.

## Trust, ownership and provenance

Folders show who maintains code, not what privilege it has. Some platform
services mint authority and belong to the [enumerated TCB](tcb.md); moving them
out of the kernel does not remove them from the audit surface. The initial
program, services and applications run in separate user address spaces.

Cross-component contracts live with the subsystem that defines them.

`kernel/contracts` owns the syscall ABI, page capabilities, and framebuffer
record. `platform/contracts` owns display, compositor, input, matrix, and
catalog protocols independently of their servers. Distribution coordination stays
in `distribution/`. Marking a package as a contract names a boundary; it does
not freeze an experimental ABI.

Internal data structures stay with their implementation. The firmware
declarations under `source/contracts/uefi` remain for port history.
Avoid collecting new kernel or platform protocols in one root. Private protocols,
manifests, proofs, migrations, and tests stay with their owners. Entry files follow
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
`tools/`. The smoke boot tests memory reclamation, preemption, user-fault
isolation, and restricted ELF loading. The Omega harness picks its entry from
`source/distribution/profile.json`.

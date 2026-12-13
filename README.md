<p align="center">
  <img alt="Cathedral — Capability-Based · Proof-Checked · Operating System" src="wiki/assets/readme/hero-dark.svg#gh-dark-mode-only" width="900"><img alt="Cathedral — Capability-Based · Proof-Checked · Operating System" src="wiki/assets/readme/hero-light.svg#gh-light-mode-only" width="900">
</p>

<p align="center">
<a href="wiki/README.md#gh-dark-mode-only"><img alt="Documentation Map" src="wiki/assets/readme/nav-docs-dark.svg" width="126"></a><a href="wiki/README.md#gh-light-mode-only"><img alt="Documentation Map" src="wiki/assets/readme/nav-docs-light.svg" width="126"></a>&nbsp;<a href="wiki/spec/README.md#gh-dark-mode-only"><img alt="Specification" src="wiki/assets/readme/nav-spec-dark.svg" width="126"></a><a href="wiki/spec/README.md#gh-light-mode-only"><img alt="Specification" src="wiki/assets/readme/nav-spec-light.svg" width="126"></a>&nbsp;<a href="wiki/design/design.md#gh-dark-mode-only"><img alt="Design" src="wiki/assets/readme/nav-design-dark.svg" width="126"></a><a href="wiki/design/design.md#gh-light-mode-only"><img alt="Design" src="wiki/assets/readme/nav-design-light.svg" width="126"></a>&nbsp;<a href="wiki/boot/boot_sequence.md#gh-dark-mode-only"><img alt="Boot Walkthrough" src="wiki/assets/readme/nav-boot-dark.svg" width="126"></a><a href="wiki/boot/boot_sequence.md#gh-light-mode-only"><img alt="Boot Walkthrough" src="wiki/assets/readme/nav-boot-light.svg" width="126"></a>&nbsp;<a href="TASKS.md#gh-dark-mode-only"><img alt="Work Index" src="wiki/assets/readme/nav-tasks-dark.svg" width="126"></a><a href="TASKS.md#gh-light-mode-only"><img alt="Work Index" src="wiki/assets/readme/nav-tasks-light.svg" width="126"></a>&nbsp;<a href="TASKS_RUST.md#gh-dark-mode-only"><img alt="Rust Lab" src="wiki/assets/readme/nav-rust-dark.svg" width="126"></a><a href="TASKS_RUST.md#gh-light-mode-only"><img alt="Rust Lab" src="wiki/assets/readme/nav-rust-light.svg" width="126"></a>
</p>

Cathedral is an operating system with instant file searches, strict performance requirements, and virtually no malware by design. The user is sovereign; no software can do anything except that which it has been granted.

Malicious software goes no further than the files, network access, and devices it was given. Every one of those permissions can be revoked. By default, these permissions are incredibly scoped. Apps cannot go poking where they do not belong.

Apps can be arbitrarily sandboxed, at almost no cost, by running them in cheap operating system clones called **Matrices**.

This is made possible by the underlying filesystem database, which allows for near-free copying and searching, and prevents data corruption. This also means 'cloning all system' is free, giving apps the illusion of their own environments.

Cathedral supports update-in-place, removing the need for the vast majority of "restart to update" prompts that plague legacy operating systems.

**Pre-alpha.** Cathedral now builds and boots end-to-end in pure Omega under QEMU/OVMF with zero Rust OS code remaining. The Omega UEFI x86-64 kernel (`source/kernel/boot/uefi/`) leaves firmware, activates persistent W^X kernel page tables, installs its 38-vector interrupt/exception/syscall table, loads multi-task `CATHBND1` v2 bundles, and serves the full 93-syscall multi-task kernel ABI to pure-Omega userspace (display, input, and CoW database storage services, stock and independent Matrices, desktop shell, and installed applications). See [the boot frontier](source/kernel/boot/uefi/README.md), [qualification](wiki/boot/omega_uefi_qualification.md), and [TASKS_RUST.md](TASKS_RUST.md) for current verification results. Real-hardware support and ARM64 bring-up remain ongoing.

The [Omega UI component source](source/distribution/libraries/omega-ui/README.md)
and standalone [Omega UI demo](source/distribution/applications/omega-ui/process/view.omg) are included
in this checkout. See the [UI build guide](tools/omega-ui/README.md) for compiler
setup and composing an app's own interface.

<a id="capabilities-and-architecture"></a>
<p align="center">
  <img alt="Part I — Capabilities &amp; Architecture" src="wiki/assets/readme/part-architecture-dark.svg#gh-dark-mode-only" width="900"><img alt="Part I — Capabilities &amp; Architecture" src="wiki/assets/readme/part-architecture-light.svg#gh-light-mode-only" width="900">
</p>

### Solved problems &nbsp;<img src="wiki/assets/readme/sec-streak-dark.svg#gh-dark-mode-only" width="112" align="absmiddle" alt=""><img src="wiki/assets/readme/sec-streak-light.svg#gh-light-mode-only" width="112" align="absmiddle" alt="">

| Legacy OS | Cathedral | How |
| --- | --- | --- |
| Copying large folders takes an eternity | Copying is instant, regardless of size. You pay when the copy changes or moves to another device. | Copy-on-write. The folder tree is decoupled from storage. |
| Searching files is slow | Search and filter run at database speed. | Files live in a database. |
| A crash or power loss corrupts your files | You land at the last consistent commit. Any object rolls back to the state before a bad change. | Storage is one transactional, versioned object store. [Filesystem as database](wiki/design/part_4_storage/00_filesystem_as_database.md) |
| Backups are manual | Files get automatic history checkpoints and can replicate across your drives. | Versioning is free under copy-on-write. |
| Updates need a reboot | Drivers, services, and compatible core changes hot-swap live, with rollback. A change that cannot prove a safe live path defers to reboot. | State migrates through checked code at a quiet point. [Updates and hot swap](wiki/design/part_5_lifecycle/01_updates_and_hot_swap.md) |
| Malware and ransomware | A compromised program, a backdoored dependency, or a hijacked agent can damage only the data it was granted. Each grant is attributable and revocable. | No ambient authority. [Capability model](wiki/design/part_1_authority/00_capability_model.md) |
| A buggy driver takes the machine down | It takes its device down, then restarts. | Drivers are confined user-mode components behind a mandatory IOMMU. [Driver model](wiki/design/part_5_lifecycle/02_driver_model.md) |
| System files clutter the disk | The disk is yours. System files live in their own realm, and each app owns a realm under its binary. | Storage is partitioned into capability-rooted realms with no global root. |
| Sandboxing needs a container runtime or a guest OS | A nested Cathedral, called a Matrix, is the sandbox. The desktop itself is one. | A Matrix owns everything its children can see. [Sandboxing](wiki/design/part_1_authority/03_security_policy_and_sandboxing.md) |
| An agent with your keys can leak them | An agent holds the right to use a secret, never its bytes. A prompt-injected agent cannot exfiltrate what it never held. The worst case is "use this key, read-only, rate-limited, inside this sandbox." | Secrets are capabilities. [Agents as principals](wiki/design/part_1_authority/06_agents_as_principals.md) |

Because the desktop is itself a Matrix, malware cannot tell whether it is sandboxed. Everything is.

### Architecture &nbsp;<img src="wiki/assets/readme/sec-streak-dark.svg#gh-dark-mode-only" width="112" align="absmiddle" alt=""><img src="wiki/assets/readme/sec-streak-light.svg#gh-light-mode-only" width="112" align="absmiddle" alt="">

Everything above follows from one rule: authority is a capability a program holds, never something it gets for free by being run. Cathedral is written in [Omega](https://github.com/CathedralOS/Omega), a language built alongside it that checks who holds what at compile time, so the rule holds by construction rather than by convention.

Every part of the system is either proved or caged. The core is written in checked Omega and trusted in full. It is what builds the cages, so nothing sits above it to confine it. Everything else, drivers included, is confined by hardware and holds only the capabilities it was granted.

<p align="center">
  <img alt="Capability and Matrix Isolation Architecture: UEFI firmware hands one root extent to the Proved core, which grants capabilities to Matrix: the desktop (Services, App, Drivers behind the IOMMU wall to Device, and a nested Matrix: a sandbox containing an Untrusted app)" src="wiki/assets/readme/plate-architecture-dark.svg#gh-dark-mode-only" width="900"><img alt="Capability and Matrix Isolation Architecture: UEFI firmware hands one root extent to the Proved core, which grants capabilities to Matrix: the desktop (Services, App, Drivers behind the IOMMU wall to Device, and a nested Matrix: a sandbox containing an Untrusted app)" src="wiki/assets/readme/plate-architecture-light.svg#gh-light-mode-only" width="900">
</p>

A Matrix is a nested Cathedral. It owns everything its children can see: their files, devices, clock, and network. The desktop is a Matrix, a sandbox is a Matrix, and a Matrix inside a sandbox is one more level of the same thing. System files are shared into each one read-only, so a new Matrix costs a set of grants rather than a guest OS. Virtual machines stay around for foreign operating systems.

### The bet &nbsp;<img src="wiki/assets/readme/sec-streak-dark.svg#gh-dark-mode-only" width="112" align="absmiddle" alt=""><img src="wiki/assets/readme/sec-streak-light.svg#gh-light-mode-only" width="112" align="absmiddle" alt="">

Every OS domain has a legacy contract, and most of them cannot answer a simple question: who can do what, why, through which path, and can I revoke it safely? Cathedral answers it by construction. Omega makes authority, effects, protocols, and state evolution visible to the compiler before a byte is emitted, so each contract is rebuilt on top of that instead of bolted on.

That means rebuilding every contract, not one:

| Domain | Legacy contract | Cathedral contract |
| --- | --- | --- |
| Authority | Users, groups, ACLs, sudo, seccomp, namespaces, all at once | One capability model. Nothing ambient. |
| Storage | A tree of byte files under a global root | A content-addressed database of typed objects, split into capability-rooted realms |
| IPC | Pipes, sockets, signals, dbus, each its own kernel mechanism | One capability-scoped shared region. Every pattern is a library over it. |
| Drivers | Kernel mode, trusted, one bug from a panic | Confined user-mode components behind an IOMMU |
| Isolation | Containers and guest kernels | Nested Matrices. Virtual machines only for foreign operating systems. |
| Updates | Replace files, reboot | Declarative, hot-swappable state transitions with rollback |
| The core | A monolith you cannot replace while running | A small proved core whose components hot-swap where a safe live path can be proved |

One technique here shares ground with [Theseus](https://www.theseus-os.com/): a single address space with language-level isolation and live component replacement, used for the proved core. It is one idea in Cathedral, not the thesis.

<a id="development-and-documentation"></a>
<p align="center">
  <img alt="Part II — Development &amp; Documentation" src="wiki/assets/readme/part-development-dark.svg#gh-dark-mode-only" width="900"><img alt="Part II — Development &amp; Documentation" src="wiki/assets/readme/part-development-light.svg#gh-light-mode-only" width="900">
</p>

### Run Cathedral

Choose a configuration in **Run and Debug**, then press **F5**. VS Code
remembers your last choice. Only **Keep changes on saved disk** opens
`build/boot-harness-rs/cathedral-storage.raw`.

For quick app and UX changes on Windows, start with **Users and nested
Matrices**. Click **New User**, then **User 1**. The desktop starts idle.
Choose an icon on the centered island, or click **Apps** to refresh the
local catalogue and see full labels. F10 opens Notes and F1 saves.
Click **Nested** to open another desktop above the
parent's bar. Click Nested on the new bar to go another level deeper.
Each bar controls its own Matrix. F11 also enters a child, F7 returns
to the parent and F8 closes the current subtree. The title-bar X exits
the Windows session. F6 opens the inspector.
Drag an edge or maximize to give the Matrices more space. The window
remembers its size and position. For a [fixed desktop size](tools/native-desktop/README.md#resize-the-desktop)
append `--size=1920x1080` to the Windows command.
To [install an independent Cathedral app](tools/native-desktop/README.md#install-a-cathedral-app),
open **Apps**, click **Install** or press **Insert** in the active Matrix,
then choose a trusted x86-64 Cathedral file. Click its new tile to run it.
The host interprets these apps and keeps each install's files private.
The saved workspace retains installs across restarts.

In the inspector F8 opens a Windows file picker. F7 reloads the selected
file or reads `build/preview.elf` if you haven't chosen one. F5 starts an
[interpreted preview](tools/native-desktop/README.md#run-an-independent-program)
with Interaction and no storage. F9 adds private storage in memory.
Try a standalone x86-64 Notes or Colors build.
Use **Try build/preview.elf** for execution under the actual kernel.

| Launch | What happens |
| --- | --- |
| Desktop · QEMU · Fresh disk every run | Opens the desktop with a new test disk. The next fresh launch replaces that test disk. |
| Desktop · Native Windows · Users and nested Matrices · Saved workspace | [Open the native desktop](tools/native-desktop/README.md) and retain profiles, Colors and saved Notes in `build/native-workspace.bin`. No guest image required. |
| Desktop · Native Windows · Saved workspace · Run last build | Open the same saved workspace immediately with the last Windows build. |
| Desktop · Native Windows · Resume last app and Matrix · Run last build | Reopen the saved user, nested level and active app. Drafts stay in the previous session. |
| Desktop · Native Windows · Interpret build/preview.elf · Run last build | Runs one known Cathedral x86-64 file with temporary memory. F7 reloads the file. |
| Desktop · Native Windows · Interpret build/preview.elf with memory storage · Run last build | Offers a private store. F5 restarts with saved records, F7 clears them and loads a replacement. |
| Desktop · Native Windows · Chooser, Colors and Notes · Temporary workspace | [Create users and nested workspaces](tools/native-desktop/README.md) with the linked apps. Session data expires when you close the window. Only Omega is required. |
| Desktop · Native Windows · Run last build | Starts the previous Windows executable immediately. Use the preceding choice to include source changes. |
| Desktop · QEMU hardware acceleration · Windows WHPX or Linux KVM · Fresh disk | Runs the interactive desktop using hardware virtualization. Requires an x86-64 host and the selected accelerator. |
| Desktop · QEMU · Try build/preview.elf · Fresh disk | Adds your prebuilt Cathedral app to the launcher on a disposable disk. [Try an ELF](tools/boot-harness-rs/README.md#try-an-independently-built-app). |
| Desktop · QEMU hardware acceleration · Try build/preview.elf · Fresh disk | Launches the same preview using WHPX or KVM. |
| Replace Preview · Run last build | [Swap an app](tools/boot-harness-rs/README.md#replace-just-the-app) without recompiling the guest. Use the same accelerator as the full preview build. Each run starts clean. |
| Desktop · QEMU · Keep changes on saved disk | Creates the saved disk if missing, updates installed programs and keeps users and changes across boots. |
| Hosted tests · Terminal only · No guest disk | Runs Colors, Notes, Chooser, policy, session or all five with controlled inputs. No GUI opens. |
| QEMU · Kernel smoke test · No data disk | Boots the kernel, checks entry into userspace and exits. |
| QEMU · Choose a test · Saved disk untouched | Automates a guest scenario. Tests that need storage recreate their own disk and can reuse it across reboots within the run. |
| Tools · Run self-tests · No VM | Checks the host tools. |

Use a current Omega compiler and matching library. On Windows the launch
terminal looks in `build/omega-compiler/release` before PATH and also looks
for QEMU in `Program Files\qemu`. See the [launch guide](tools/boot-harness-rs/README.md#vs-code-launches)
for prerequisites and disk locations. To open a fresh desktop on Linux:

```sh
omega --target linux_x86_64 --build-dir build/tools/harness tools/boot-harness-rs/harness/build.omg
build/tools/harness/omega-program --boot "$PWD" "$(command -v omega)" linux_x86_64 interactive-fresh-stage 120000 256 "$(command -v qemu-system-x86_64)" "${OVMF:--}" "${OMEGA_LIBRARY_ROOT:--}" "$LLVM_BIN"
(cd build/boot-harness-rs/interactive-fresh-stage && xargs -0 qemu-system-x86_64 < qemu.args)
```

The QEMU process inherits the terminal's graphical session and audio settings.
The automated `matrix-desktop-test` boot mode exercises the nested desktop and
persistence suite. For a shorter edit cycle, [choose a hosted check or an
installed test with controlled services](tools/boot-harness-rs/README.md#choosing-a-test).
See [OS verification and handoff](TASKS_RUST.md) for recent results.

### Repository layout &nbsp;<img src="wiki/assets/readme/sec-streak-dark.svg#gh-dark-mode-only" width="112" align="absmiddle" alt=""><img src="wiki/assets/readme/sec-streak-light.svg#gh-light-mode-only" width="112" align="absmiddle" alt="">

```text
wiki/          specifications, design, architecture, explainers, proposals, drafts
source/
  contracts/   the frozen ABI
  kernel/      boot, core mechanisms and CPU architecture
  platform/    shared services, device drivers and libraries
  distribution/ Cathedral's built-in distro: composition, matrices, shell and apps
tools/         host-side tooling that never ships
```

The single `source/distribution/` directory owns the shipping boot profile
(`source/distribution/profile.json`), matrices, shell, settings, and
applications on top of the shared platform; kernel and platform never import
distribution code, so a fork can replace that directory. See the
[layout](wiki/architecture/repository_layout.md), [TCB](wiki/architecture/tcb.md)
and [ADR 0002](wiki/decisions/0002-kernel-platform-distribution.md).
The [discoverability guide](wiki/architecture/discoverability.md) maps executable
entrances and the rules for keeping each level navigable.
Run `omega run --psi-work-budget 100000000 tools/source-layout/build.omg -- --root /` to check the implemented boundaries.

### Documentation &nbsp;<img src="wiki/assets/readme/sec-streak-dark.svg#gh-dark-mode-only" width="112" align="absmiddle" alt=""><img src="wiki/assets/readme/sec-streak-light.svg#gh-light-mode-only" width="112" align="absmiddle" alt="">

Start at the [documentation map](wiki/README.md). It separates what is promised (the specification) from why (design) and from what is still being explored (proposals, drafts, speculation). The [design index](wiki/design/design.md) has the reading path and the chapter map.

### Relationship to Omega &nbsp;<img src="wiki/assets/readme/sec-streak-dark.svg#gh-dark-mode-only" width="112" align="absmiddle" alt=""><img src="wiki/assets/readme/sec-streak-light.svg#gh-light-mode-only" width="112" align="absmiddle" alt="">

The two repositories evolve together. Omega supplies the proof, effect, capability, and versioned-data machinery. Cathedral is the first system large enough to put real pressure on it. Where a chapter needs a language feature Omega does not have yet, it says so and links the Omega chapter.

The chapters Cathedral leans on most:

- [Capabilities, Effects, And Boundaries](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_19_capabilities_effects_boundaries.md)
- [Domains](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_8_domains.md)
- [Machines](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_3_machines.md) and [States And Transitions](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_4_states_transitions.md)
- [Versioned Data](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_14_traits.md#versioned-data)
- [Wire Protocols](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_14_traits.md#wire-protocols)
- [Proof Obligations](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_9_proof_obligations.md)

<p align="center">
  <img alt="Cathedral Colonnade Footer" src="wiki/assets/readme/footer-portal-dark.svg#gh-dark-mode-only" width="900"><img alt="Cathedral Colonnade Footer" src="wiki/assets/readme/footer-portal-light.svg#gh-light-mode-only" width="900">
</p>

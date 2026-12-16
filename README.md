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

**Pre-alpha.** Cathedral now builds and boots end-to-end in pure Omega under QEMU/OVMF with zero Rust OS code remaining. The Omega UEFI x86-64 kernel (`source/kernel/boot/uefi/`) leaves firmware, activates persistent W^X kernel page tables, installs its 38-vector interrupt/exception/syscall table, loads multi-task `CATHBND1` v2 bundles, and serves the full 93-syscall multi-task kernel ABI to pure-Omega userspace (display, input, and CoW database storage services, Boot Matrix, user session, stock and independent Matrices, and installed applications). See [the boot frontier](wiki/architecture/kernel/boot.md#boot-and-handoff), [qualification](wiki/boot/omega_uefi_qualification.md), and [TASKS_RUST.md](TASKS_RUST.md) for current verification results. Real-hardware support and ARM64 bring-up remain ongoing.

The [Omega UI component source](source/distribution/libraries/omega-ui/README.md)
and standalone [Omega UI demo](source/distribution/applications/omega-ui/process/view.omg) are included
in this checkout. See the [UI build guide](wiki/tools/hosted/ui.md) for compiler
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

Choose **QEMU** or **CINE** in **Run and Debug** and press **F5**.
VS Code asks which install to use on each run. **Fresh install** is the
default and leaves your saved data alone.

| Target | Fresh install | Saved install |
| --- | --- | --- |
| QEMU | Boot the full OS on a disposable guest disk. | Keep guest changes in `build/boot-harness-rs/cathedral-storage.raw`. |
| [CINE](wiki/tools/desktop/overview.md) | Open a temporary workspace on Windows or Linux x86-64. | Keep users, apps and files in `build/native-workspace.bin`. |

For quick app and UX changes, choose **CINE**. Click **New User**, then **User 1**. The desktop starts idle.
Click an icon to open an app. The four-square grid refreshes the local
catalogue. **F10** opens Notes and **F1** saves. Click the folder or
press **Ctrl+E** for Files, where Applications lists the app names.
Click the centered sparkle field or press **Ctrl+Space** for
[Ask](wiki/tools/desktop/operations.md). Try `open files`, press Enter
to review, then Enter again to approve. You can
[move, resize, snap and stack windows](wiki/tools/desktop/overview.md#work-with-several-windows).
With LLVM installed, CINE stages the same [six desktop executables](wiki/tools/desktop/stock.md)
as a fresh interactive guest disk. Chooser runs the user picker and the
bar in each Matrix, Background paints the wallpaper, and Notes and Colors
open from the bar. New profiles get [Files and Folio](wiki/tools/desktop/utilities.md#edit-a-workspace-document).
Press **Ctrl+E**, choose **Documents**, press **F2**, type a name and press **Enter**. Approve creation,
open the document, then use **Ctrl+S** to propose saving an edit. Use
**Ctrl+D** for previously published Notes. Without LLVM the desktop uses
the linked tools.

On QEMU open **Apps** and press **F** for [Files](wiki/architecture/distribution/workspace.md#files-and-named-documents-in-the-installed-matrix).
Choose **Documents** with **Left**. Press **F2** to create a named document.
The current Matrix's bar reviews creation, opening in Folio and saving.
The guest currently offers a single folder. CINE also supports subfolders
and choosing another editor such as [Jot](wiki/architecture/distribution/apps/notes.md#jot).

On either target, open two apps, click the four-square grid and press
**T** to tile them. Click inside a pane to type there. Open the grid and
press **S** to return to a single view. You can also use the two layout
icons when the grid has room. Saved CINE workspaces remember the arrangement.

Click the blue frame with a purple inset to enter **Nested** above the
parent's bar. Click the same icon on the new bar to go another level deeper.
Each bar controls its own Matrix. In CINE, Nested opens in a movable,
resizable window. **Ctrl+F11** toggles maximize. F11 enters a child, F7
returns to the parent and F8 closes the current subtree. F6 opens the
inspector. Keep launching Nested to go deeper: the host parks earlier
windows in memory. Only the first three levels persist across restarts.
Drag an edge or maximize to give the Matrices more space. On Windows the window
remembers its size and position. For a [fixed desktop size](wiki/tools/desktop/overview.md#resize-the-desktop)
append `--size=1920x1080` to the CINE command.
To [install an independent Cathedral app](wiki/tools/desktop/overview.md#install-a-cathedral-app),
click the grid and then **+** or press **Insert** in the active Matrix,
then choose a trusted x86-64 [Cathedral executable (`.cxe`)](wiki/tools/packaging/programs.md#build-a-cathedral-executable).
Click its new tile to run it. For larger text, click **1x** in its
title bar. Click **2x** to switch back.
The host interprets these apps and keeps each install's files private.
The saved workspace retains installs across restarts.
Try [Folio](wiki/architecture/distribution/apps/folio.md#folio) to write and
reopen private text files. Its normal build includes the launcher's
[title and icon](wiki/tools/packaging/programs.md#app-title-and-icon).
A draft prompts on close. Saving to private storage clears that prompt.
In CINE you can [open a saved note as a copy](wiki/tools/desktop/utilities.md#open-a-copy)
in Folio or ask to `open folio`. Right-click the closed app's icon to
[review an update](wiki/tools/desktop/overview.md#update-an-installed-cxe).

In the inspector F8 opens a file picker on Windows or a path prompt on Linux. F7 reloads the selected
file or reads `build/preview.cxe` if you haven't chosen one. For older
builds it tries `.cth` then `.elf` only when the preceding file is missing.
F5 starts an
[interpreted preview](wiki/tools/desktop/overview.md#run-an-independent-program)
with Interaction and no storage. F9 adds private storage in memory.
Try a standalone x86-64 Notes or Colors build.
For a full kernel run, [try the app in QEMU](wiki/tools/boot/harness.md#try-an-independently-built-app).

Use a current Omega compiler and matching library. The kernel requires
[nested assembly machines and assembly trait implementations](https://github.com/CathedralOS/Omega/pull/18548)
with [ordinary arguments for privilege transfers](https://github.com/CathedralOS/Omega/pull/18585).
The stock 0.1.0-alpha.5 release predates both changes.

On Windows the launch
terminal looks in `build/omega-compiler/release` before PATH and also looks
for QEMU in `Program Files\qemu`. See the [launch guide](wiki/tools/boot/harness.md#vs-code-launches)
for prerequisites and disk locations. For CINE on Linux x86-64, use a local 24-bit X11 or XWayland display.
The direct build uses the linked apps. Run from the repository root.

```sh
omega build --target linux_x86_64 --build-dir build/host/desktop tools/desktop/build.omg
build/host/desktop/omega-program
```

Append `--saved` for persistence or `--check` for headless checks.

On Apple silicon and Intel Macs, the [portable CINE checks](wiki/tools/desktop/overview.md#portable-workspace-checks-on-macos-and-linux)
build the linked workspace tests. The interactive host currently runs on
Windows and Linux x86-64.

For a fresh full OS boot on Linux, run the following commands.

```sh
omega build --target linux_x86_64 --build-dir build/host/harness tools/boot/harness/build.omg
build/host/harness/omega-program --boot "$PWD" "$(command -v omega)" linux_x86_64 interactive-fresh-stage 120000 256 "$(command -v qemu-system-x86_64)" "${OVMF:--}" "${OMEGA_LIBRARY_ROOT:--}" "$LLVM_BIN"
(cd build/boot-harness-rs/interactive-fresh-stage && xargs -0 qemu-system-x86_64 < qemu.args)
```

The QEMU process inherits the terminal's graphical session and audio settings.
The automated `matrix-desktop-test` boot mode exercises the nested desktop and
persistence suite. For a shorter edit cycle, [choose a hosted check or an
installed test with controlled services](wiki/tools/boot/harness.md#choosing-a-test).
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
Run `omega run --psi-work-budget 100000000 tools/checks/source-layout/build.omg -- --root /` to check the implemented boundaries.

### Documentation &nbsp;<img src="wiki/assets/readme/sec-streak-dark.svg#gh-dark-mode-only" width="112" align="absmiddle" alt=""><img src="wiki/assets/readme/sec-streak-light.svg#gh-light-mode-only" width="112" align="absmiddle" alt="">

[Run a tool or choose a test](wiki/tools/index.md) · [Find its implementation](tools/README.md)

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

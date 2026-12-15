# 0001: Repository Layout

The folder grouping and composition placement below were superseded by
[ADR 0002](0002-kernel-platform-distribution.md) on 2026-10-09. Kept here for
decision history; see the architecture layout guide for the live tree.

Status: **accepted** (2026-07-02); licensed-port policy clarified 2026-09-20
by `PORT-000` in [`TASKS_OMEGA_PORTS.md`](../../TASKS_OMEGA_PORTS.md).

## Context

Before writing the first line of runtime code, the source tree needs a fixed
layout. Otherwise folders pile up ad hoc, trust edges disappear, and the repo
becomes the "littered with incoherent folders" mess we want to avoid — like
Linux, where `drivers/` dwarfs everything and no privilege edge is easy to spot.

The owner's core requirement: the tree must be effortless to navigate. Scanning
the folders alone should tell you where the kernel ends and what is a service,
app, or boot code without opening a file.

Two sibling repos shaped this layout. Dolrus (`C:\Projects\Dolrus`) showed the
process: design the whole tree in one doc first, stress-test it against real
code, and never create empty placeholder folders. Omega (`../../../Omega/`)
showed the enforcement: folders define the architecture, a build-failing test
checks downward-only dependencies, and every concept has one owner. A review of
Linux, Fuchsia, seL4, Redox, SerenityOS, Haiku, Theseus, MINIX 3, and Plan 9
cataloged the traps to avoid.

Full rationale lives in
[`../architecture/repository_layout.md`](../architecture/repository_layout.md);
this ADR records the decisions.

## Decision

1. **Root separates the OS from everything around it.** Repo root holds
   `README.md`, `wiki/` (docs), `tools/` (host tooling that never ships), and
   `source/` (the OS). Root answers "what is this repository"; `source/` answers
   "what is the OS."

2. **`source/` is ordered by trust, descending.** Its subfolders are:
   `contracts/` (the frozen ABI), `core/` (the proved kernel TCB), `foundation/`
   (kernel-safe primitives shared with userspace), `services/`, `drivers/`,
   `libraries/`, `applications/`, and `boot/`. You can see the privilege edge at
   a glance: `core/` is the kernel; everything else is userspace or boot.

3. **Dependencies flow downward only, checked automatically.** A port of Omega's
   `omega-architecture-test` enforces the dependency law (failing builds on any
   upward edge or stale allowlist entry so rules only tighten). Userspace never
   depends on `core/`; it targets `contracts/`, which `core/` implements, making
   the kernel a leaf in the build graph.

4. **Folders are for navigation; manifests carry security facts.** Drivers,
   services, and apps are all Omega packages holding capabilities. Grouping them
   separately helps humans read the tree; it grants no special privilege. Each
   folder's `CHARTER.md` states this.

5. **The TCB is distributed and listed in one place.** A handful of `services/`
   mint authority and belong to the TCB. That status lives in their manifests
   and in [`../architecture/tcb.md`](../architecture/tcb.md), never in folder
   position. `core/` stays a small, auditable kernel.

6. **No empty scaffolds.** Create folders and packages only when real code
   lands. The layout doc maps the planned tree with status markers; the
   filesystem holds only real files (adopted from Dolrus ADR-0001).

7. **Artifacts stay with their owner; only the frozen ABI centralizes.** No
   `manifests/`, `schemas/`, or `worlds/` dumping grounds. Manifests live inside
   their package, a "world" is a runtime Matrix (not a source folder), and only
   tier-1 contracts share `contracts/`.

8. **One target language, one monorepo.** Cathedral maintains Omega code in one
   repo without linking Rust crates or importing their ambient-authority APIs.
   Licensed derivative translations may keep useful layouts, algorithms, and
   tests. Primary specs, licensed derivatives, and clean Cathedral integration
   stay distinct under the
   [porting policy](../architecture/prior_art_and_hardware_facts.md).
   Translations live in their target layer with `PORT.md`, tests, upstream maps,
   and notices in `THIRD_PARTY_NOTICES.md`. Studied checkouts stay gitignored in
   `reference_code/` with no committed Rust vendor tree. Untypeable ports stay
   out of production builds, integration is reviewed separately, and translating
   source never proves ABI or hardware behavior. Keeping everything in one repo
   lets a change to `core/` and its proofs land in one atomic commit — the main
   advantage over seL4's and Redox's split repos.

## Consequences

On 2026-10-08 the owner added a parallel Rust bring-up lab. The retired `source-rs/` tree mirrored
the Omega layers with its own Cargo workspace and host tools in
`tools/boot-harness-rs/`, while `source/` held the Omega OS. The lab allowed
Rust crates and unsafe hardware code without establishing Omega proofs or
admission rules. See [the archived lab guide](https://github.com/CathedralOS/Cathedral/blob/103c46f0cfe572ea984cf2e5cd2110105c72985d/source-rs/README.md).

- Trust edges are easy to read from the tree, and `tcb.md` answers "what must I
  trust" in one place.
- Clear placement rules ("if behavior is X, it belongs in Y") plus automated
  layer checks prevent re-litigating where new code goes.
- Day one starts with `README.md` + `wiki/` + `source/`; `tools/` and `source/`
  subfolders appear only with real code — starting with `source/kernel/boot/uefi/`,
  a minimal `source/kernel/core/`, and boot-handoff types in `source/contracts/`
  (per `../../../Omega/wiki/cathedral_alignment.md`).
- Charters and the dependency test land alongside the first packages they cover.

## Follow-up

- Add each `source/` subfolder's `CHARTER.md` when its first package lands.
- Port `omega-architecture-test` to check Cathedral's package graph once one
  exists.
- Keep `tcb.md` current whenever a chapter adds or removes a minter.
- Write new ADRs only for structural choices not already covered here or in the
  layout doc.

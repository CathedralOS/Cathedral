# UEFI raw-contract port

## Build roots

The kernel's live firmware ABI is in [firmware](../../../../source/contracts/uefi/firmware). Its Build selects
the table fields for OutputString, GetMemoryMap, ExitBootServices and
HandleProtocol. The [calling](../../../../source/contracts/uefi/calling) package implements their UEFI x86-64
argument placement and the physical and semantic entry plans. The
[hosted canary](../../../../tools/uefi-calling-policy-canary) exercises those
policies. The [raw](../../../../source/contracts/uefi/raw) inventory and [memory](../../../../source/contracts/uefi/memory) package have separate
roots so raw declarations do not enter the kernel ABI compilation.

The source check on Omega `f3977b1c` compiled 56 source files with the bundled
system library, and dependency package review completed cleanly for all three
source packages (`cathedral_uefi`, `cathedral_uefi_calling`, and `system`),
retaining the firmware lifetime on `LoadedImageAccess::discover`'s typed
reference output (`boundary.reference_outputs`). To reproduce both results, run

```sh
omega --check --target uefi_x86_64 source/contracts/uefi/firmware/build.omg
omega packages update --project source/contracts/uefi/firmware --target uefi_x86_64
```

Combining `cathedral_uefi` with the independent UEFI physical-entry smoke
(`tools/boot-harness/firmware-arrival`) also builds to a PE32+ image on Omega
`f3977b1c` after settling shared dependencies before sibling Builds run.

The [hosted firmware layout test](https://github.com/CathedralOS/Cathedral/tree/f44fa2571184605842b40e997c5cc015eda2bc39/tools/ports/uefi-firmware-layout)
uses the complete firmware package and the bundled system library. A native
Linux x86-64 executable checked the sizes and alignments of seven source
carriers and 39 field offsets. These include the four native function slots
and the image base and size. To reproduce the measurements, run

```sh
omega build --target linux_x86_64 --build-dir build/uefi-firmware-layout tools/ports/uefi-firmware-layout/build.omg
build/uefi-firmware-layout/omega-program
```

The Header, Text Output prefix, Boot Services prefix and Loaded Image protocol
select explicit x86-64 `FixedLayout` policies. The four native function
bindings reflect the named fields of the selected table schemas. The native
consumer checked the same seven sizes and alignments and the same 39 field
offsets with these policies. In the initial native run, changing the expected
HandleProtocol slot from 152 to 160 made the control trap.

The richer System Table still uses default storage for its two firmware
borrows. Selecting the 120-byte x86-64 foreign layout for that type makes
Omega `115110a7` reject field key 11 at offset 96 because the selected Boot
Services referent extends past the fixed storage. The physical entry needs a
validated representation of the stored borrow there. The protocol GUID and
writable protocol-result slot also retain their default source storage.

The x86-64 target selects its physical entry by the bundled
`system/uefi_x86_64_entry.omg` requirement and package identity. Its table
currently carries `console_out` and `boot_services` as `u64`. The kernel's
richer table model still needs an admitted connection to that target entry.
Omega specifies a typed console borrow for returning applications in its
[UEFI entry specification](https://github.com/CathedralOS/Omega/blob/115110a7/wiki/spec/build/uefi_entry.md#returning-application-versus-os-handoff).

## Historical UEFI-000 inventory

The sections below record the September 2026 inventory. The Build roots and
compiler results above describe the subsequent firmware contract migration.

- Queue task: **UEFI-000**, reconciliation of existing declarations in
  `uefi.omg` and `boot_services.omg` before raw-contract extension.
- Current stage: **inventoried**. This does not claim the complete `uefi-raw`
  crate is inventoried or transcribed.
- Reviewed: 2026-09-20, Cathedral base
  `c70c54418cff04731c02fbec48d095e7122dec69`.
- Omega reviewed: `eaa7993a23623cd8fabf45350340479c5c9c7879`.
- Source review: all declarations and fields of the existing two-file subset,
  their pinned upstream counterparts and the specification references in
  [RECONCILIATION.md](RECONCILIATION.md).
- Production inclusion: existing contracts are reached by
  [`source/kernel/boot/uefi/build.omg`](../../../../source/kernel/boot/uefi/build.omg). This inventory adds
  no source declarations or build reach.
- Remaining work: UEFI-001–009 cover the raw crate, layouts, values, operations,
  omitted files, test vectors and compiler verification; UEFI-010 owns producer
  and consumer fixtures. Existing policy/source migration remains separate.

## Upstream pin and licensing

- Project: [rust-osdev/uefi-rs](https://github.com/rust-osdev/uefi-rs).
- Exact commit: `c0facddf9ba42b74906a37fca2869e6cdbc8da6a`.
- Crate: `uefi-raw` 0.16.0.
- Optional checkout: repository-root `reference_code/rust-osdev/uefi-rs/`.
- Verified license: `MIT OR Apache-2.0` in root `Cargo.toml`, inherited by
  `uefi-raw/Cargo.toml`; scoped texts in `uefi-raw/LICENSE-MIT` and
  `uefi-raw/LICENSE-APACHE`, with matching source SPDX headers.
- Preserved expression for derivative translations: `MIT OR Apache-2.0`.
  Existing Cathedral definitions were authored as primary-spec facts and local
  adapters; reconciliation does not retroactively relabel all local policy as
  upstream-derived code.
- Retained texts: [MIT](../../../../licenses/rust-osdev/uefi-rs/uefi-raw/LICENSE-MIT),
  [Apache-2.0](../../../../licenses/rust-osdev/uefi-rs/uefi-raw/LICENSE-APACHE).
- Root record: [THIRD_PARTY_NOTICES.md](../../../../THIRD_PARTY_NOTICES.md).
- Modified files for this slice: new `PORT.md` and `RECONCILIATION.md` only.
  No upstream Rust vendor files or translation bodies are included by UEFI-000.
- Pin audit: exact checkout HEAD and manifest/license files reviewed on
  2026-09-20. Future pin changes follow the separate
  [license audit procedure](../../../../licenses/rust-osdev/README.md).

## Source and public-symbol map

The exhaustive declaration and field map is
[RECONCILIATION.md](RECONCILIATION.md#every-existing-top-level-declaration).
The claimed slice is the **existing Cathedral subset**, not the entire contents
of each Rust file mentioned below. Unrepresented upstream declarations remain
outside this slice and must be inventoried by the later whole-crate slices.

| Upstream path, relative to `uefi-raw/src` | Cathedral file / scope | Origin category | Disposition |
| --- | --- | --- | --- |
| `status.rs::Status`, three associated constants | `uefi.omg::EfiStatus`, three `EFI_*` statuses | primary-spec facts, upstream cross-check | Existing x64 wrapper and values inventoried. |
| `lib.rs::Handle` | `uefi.omg::EfiHandle` | primary-spec fact / local wrapper | Inert bits, not authority. |
| `protocol/console.rs::SimpleTextOutputProtocol` first two fields, `output_string` signature | `uefi.omg::TextOutputProtocol`, trait and leaf | raw prefix plus original adapter | Prefix and fixed-string policy inventoried; suffix omitted from existing code. |
| `table/header.rs::Header` | `uefi.omg::EfiTableHeader` | primary-spec facts | Complete field map; revision wrapper removed. |
| `table/system.rs::SystemTable`, `SIGNATURE` | `uefi.omg::EfiSystemTable`, signature | primary-spec facts / checked-view deviation | Complete field sequence; semantic references differ from raw pointers. |
| `table/revision.rs::Revision::EFI_2_00` | `EFI_MIN_SUPPORTED_REVISION` | fact selected by local policy | Minimum version is local admission policy. |
| `table/boot.rs::MemoryType`, `MemoryAttribute`, `MemoryDescriptor`, two function signatures, BootServices prefix | `boot_services.omg` raw declarations and boundaries | primary-spec facts / original adapters | Every existing tag, field and operation mapped; suffix and missing constants recorded. |
| No raw upstream equivalent | calling policy, `UefiApplication`, size thresholds, reserved mask, `MapKey`, `FinalMemoryMap` | original policy / adapter | Explicitly not generic upstream translation. |

The [header inventory](https://github.com/CathedralOS/Cathedral/blob/f44fa2571184605842b40e997c5cc015eda2bc39/tools/ports/fixtures/uefi-header.inventory.json)
checks the complete pinned Header file and six mapped declaration/field anchors.
Run `python3 tools/ports/inventory.py check tools/ports/fixtures/uefi-header.inventory.json
--checkout reference_code/rust-osdev/uefi-rs --require-transcribed` from the root.
It passes; this reconciliation's broader coverage claim remains its explicit
two-file declaration map.
Do not interpret it as a whole-crate inventory success.

## Primary specifications and representation vectors

The companion map cites UEFI §§2.3, 4.1–4.4, 7.2.1, 7.2.3, 7.4.6, 12.4 and
Appendix D. Its geometry tables are **derived expectations**, not measured output:
x86-64, little endian, 64-bit pointers/UINTN, UEFI x64 calling convention.

Expected shapes are header 24/8, full System Table 120/8, current text-output
prefix 16/8 versus complete 80/8, descriptor 40/8, and Boot Services prefix
240/8 versus complete 376/8 (size/alignment in bytes). Complete field-offset
and missing-suffix tables appear in the companion map.

No machine-readable vectors are claimed by UEFI-000. Upstream generation and
Omega comparison: **not run**. Other architectures are unsupported by the
current local `u64` specialization. Primary-text verification of the
hot-pluggable bit remains pending because the official PDF search extract
conflicted with the pinned value and full retrieval returned HTTP 403;
[details](RECONCILIATION.md#outstanding-primary-source-discrepancy).

## Translated tests and fixtures

None in UEFI-000. This is a reconciliation task and contains no new behavior.
The pinned `table/boot.rs` compile-time descriptor size/alignment/offset asserts
are identified for UEFI-001 vectors; `table/revision.rs::tests::test_revision`
and status tests belong to their later scalar translation slices. Historical
boot-success comments are not refreshed test evidence.

## Omega blockers and boundary seams

| Blocker / obligation | Evidence and scope | Work that continues |
| --- | --- | --- |
| `omega:named-calling-policy` | Current [calling-plan spec](https://github.com/CathedralOS/Omega/blob/7c4e09cba19342a2669127454f8bb2636b6c51ec/wiki/spec/build/calling_plans.md) requires `Calling<C, Policy>`; [implementation README](https://github.com/CathedralOS/Omega/blob/40e8cebe622b814a827c18782ddbb2fd2f3d1e59/omega-rust/omega/representations/calling-conventions/README.md) records only `Calling<C>` source vocabulary. No diagnostic run in this documentation slice. | Inert tables, constants, mappings and host vectors. |
| Pointer backing, access, retention and boot lifetime | [Foreign storage](https://github.com/CathedralOS/Omega/blob/7c4e09cba19342a2669127454f8bb2636b6c51ec/wiki/spec/build/foreign_storage.md) requires authority separately from `address`/`Ptr<T>`. Existing shared console view cannot by itself authorize foreign state mutation. | Document raw signatures; implement checked adapters against established contracts later. This is not itself an unresolved language design. |
| Legacy `uefi_x64 machine` and commented use-site `Uefi` layout | Current requirement-owned calling-policy and explicit layout rules differ from legacy source. No current compilation claim. | Source migration and authored fixed layouts are engineering work. |

`PORT-BLOCKED[omega:named-calling-policy]: select an exact named CallingPolicy
conformance on each boundary requirement.` No source seam is edited by this
inventory; a later boundary migration must place the marker at its unresolved
source declaration. Programmable overlays/runtime-stride source forms are
future raw-corpus blockers only where actually needed; they do not block fixed
record transcription here.

For upstream `unsafe` function pointers, the required invariants are valid
service/protocol backing, selected ABI, live firmware phase, nonaliasing writable
outputs, exact buffer bounds/alignment and nonretention/retention contracts.
Table slots are inert data until an admitted boundary establishes those facts.

## Deliberate deviations

See [full reconciliation](RECONCILIATION.md#collisions-ownership-and-migration):
64-bit scalar wrappers, raw pointers represented as references, fixed 19-unit
text and 64-KiB map carriers, incomplete table/protocol prefixes, implicit
memory-descriptor padding, local revision/size/reserved-bit admission policy,
and local semantic-entry calling policy. `BootServices` already names a
boundary trait and conflicts with the upstream raw table name. None of these
is silently redefined by this slice.

## Cathedral integration and authority

The [contracts charter](../../kernel/charters.md#early-contract-scope) owns raw ABI. The
[entry handoff](../../../spec/boot/uefi_entry_handoff.md) and
[boot-services transition](../../../spec/boot/uefi_boot_services.md) own
Cathedral policy. A raw address, memory descriptor or successful parsing result
cannot establish firmware authority or RAM custody. Runtime Services have a
separate lifetime after Boot Services end.

Existing build reach is `source/kernel/boot/uefi` → `source/contracts/uefi`; the
calling-policy canary also consumes the contract. No new source enters these
roots in this slice. No authority adapter, grants, hardware execution or
producer/consumer integration is newly implemented or verified.

## Verification commands and results

Commands run from the Cathedral repository root on 2026-09-20:

| Check | Command / action | Result and scope |
| --- | --- | --- |
| Upstream pin | `git -C reference_code/rust-osdev/uefi-rs rev-parse HEAD` | Exact pinned `c0facddf9ba42b74906a37fca2869e6cdbc8da6a`. |
| Omega pin | `git -C ../Omega rev-parse HEAD` | `eaa7993a23623cd8fabf45350340479c5c9c7879`. |
| Source / license review | Read both local files and the upstream paths listed above; inspect root/crate manifests and scoped license files | Declaration and provenance review only. |
| Layout/value comparison | Not run | Derived expectations only. |
| Omega typecheck / translated tests | Not run | Documentation-only inventory; no new translation claimed. |
| Affected canary | `tools/uefi-calling-policy-canary/run.sh`, inspected but not executed | Still invokes historical `omega-cli`; harness migration is engineering work. |
| Hardware / integration | Not run | No boot or runtime claim. |

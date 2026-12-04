# <Package / precisely named translation slice>

> Copy this file beside the ported package as `PORT.md`. Replace every placeholder; use `none` or `not run` with a reason when applicable. Paths are relative to this port directory unless noted.

## Scope and status

- Queue task(s): `<task IDs>`.
- Claimed upstream slice: `<crate/modules/files; explicit exclusions>`.
- Current stage: `inventoried`.
- Stage date / Cathedral revision reviewed: `<date / revision>`.
- Source review: `<reviewed files/specification editions and sections>`.
- Production build inclusion: `<excluded, or exact build root and dependency>`.
- Remaining implementation work: `<work still required; not a language blocker>`.

Pick the highest stage met by the **whole claimed slice** and list mixed per-file stages in the source map. A task is done only when its own deliverables are met, even if the port's overall stage is earlier.

| Stage | Minimum evidence; list remaining limits below |
| --- | --- |
| `inventoried` | Pinned source and license reviewed; files and public symbols mapped with omissions and blockers. No translation or compile success implied. |
| `transcribed` | Port written and checked against its inventory; deviations and blocked boundaries listed; upstream tests ported or saved as unexecuted fixtures/vectors. No compile or ABI success implied. |
| `typechecked` | Exact Omega commit, target, and commands check the claimed code. Excluded or blocked items cannot inherit this stage. |
| `tested` | Claimed ported tests execute and pass; list covered and unrun cases separately. Host-only vector checks do not count. |
| `integrated` | Named Cathedral builds, adapters, and authority/lifecycle checks pass. Record hardware runs separately; integration does not imply hardware testing. |

## Upstream pin and licensing

- Project / repository URL: `<URL>`.
- Exact upstream commit: `<full commit ID; never a branch name alone>`.
- Upstream crate/version (informational): `<crate/version>`.
- Optional local checkout: `<repository-root-relative reference_code/...>`.
- License at this pin: `<SPDX expression verified from pinned files>`.
- Preserved/chosen license: `<MIT OR Apache-2.0 for substantial queued translations unless owner chooses otherwise>`.
- Pinned license/notice paths: `<paths and any per-file exceptions>`.
- Retained license texts / notices: `<links to committed files>`.
- Root notice entry: `<link to THIRD_PARTY_NOTICES.md entry>`.
- Modified-file identification: `<source headers or explicit complete mapping>`.
- Pin audit: `<date, source/license checks; link separate pin-change review if any>`.

Label each file as original Cathedral code, hardware/spec facts, or derivative port. Copying structure, algorithms, tests, or prose keeps upstream origin even after rewriting syntax.

## Source and public-symbol map

- Machine-readable inventory: `<path; exact upstream slice and symbol coverage>`.
- Inventory command/result: `<command and evidence link; absent checkout is failure>`.

| Upstream path / symbol or explicit symbol set | Cathedral file / symbol | Origin category | Disposition / stage | Reason, blocker, or deviation |
| --- | --- | --- | --- | --- |
| `<path::symbol>` | `<file::symbol, or none>` | `<fact / derivative / original adapter>` | `<mapped / omitted / blocked; stage>` | `<reason or none>` |

Map every file, public constant, type, and function in the claimed slice (link a companion file if huge). Omitted symbols need a reason; unlisted symbols are not omissions. Check existing local declarations for collisions before adding parallel types.

## Primary specifications and representation vectors

| Declaration / fact | Governing specification, edition, section | Upstream cross-check | Vector/fixture path and target profile |
| --- | --- | --- | --- |
| `<declaration>` | `<specification citation>` | `<pinned path/symbol>` | `<path; pointer width, endianness, ABI>` |

Record sizes, alignments, field offsets/order, tags, flags, GUIDs, and status codes. Distinguish spec expectations, upstream expectations, measured upstream values, and measured Omega values; log any mismatch and unsupported profiles.

- Vector format/version: `<format/version>`.
- Upstream generation command and environment: `<command, compiler, target; or not run>`.
- Omega comparison command/result: `<command and output; or unavailable with blocker>`.
- Layout/ABI claim: `<exact observed coverage; unmeasured when no consumer exists>`.

## Translated tests and fixtures

| Upstream test/path or spec case | Cathedral test/vector | Cases and expected outcome | Execution state / evidence | Blocker |
| --- | --- | --- | --- | --- |
| `<test>` | `<path>` | `<normal/boundary/malformed/overflow>` | `<passed / failed / not run; command/result>` | `<ID or none>` |

Mark new tests with no upstream counterpart as locally authored. Upstream Rust tests and host vector checks do not count as passing Omega tests; unrun ported tests stay labelled fixtures or vectors.

## Omega blockers and boundary seams

| Blocker ID | Affected declarations/tests | Required language behavior / unresolved design | Contract and implementation evidence | Minimal reproducer / exact diagnostic | Work that can continue |
| --- | --- | --- | --- | --- | --- |
| `omega:<short-name>` | `<symbols>` | `<required behavior>` | `<spec path/section, Omega revision/source>` | `<command/fixture/diagnostic; or not attempted and why>` | `<independent work>` |

Put `PORT-BLOCKED[omega:<short-name>]: <required behavior>` at every unresolved source boundary and list it here. Never guess language semantics or edit Omega just to make a port compile. Only real compiler gaps or unsettled language designs are blockers—normal implementation work and missing local tools are not.

For every upstream `unsafe` block, note the invariant it relied on and whether ordinary Omega proves it or a named boundary must establish it (lifetimes, aliasing, bounds, external writes, calling/ownership rules). Parsed addresses and ABI fields grant no memory or service permission.

## Deliberate deviations

| Upstream behavior / ABI / API | Cathedral translation | Reason and impact | Compatibility/test evidence |
| --- | --- | --- | --- |
| `<behavior>` | `<change or omission>` | `<reason; policy belongs in adapter>` | `<evidence or unverified>` |

Write `none` only after reviewing the source map. Separate local policy from generic behavior, including temporary restrictions and planned migrations.

## Cathedral integration and authority

- Owning layer and charter: `<path/link>`.
- Pure representation/algorithm API: `<symbols>`.
- Authority-bearing operations and named boundaries: `<I/O, MMIO, firmware calls, DMA, instructions, etc.>`.
- Cathedral adapter and grants/lifecycle review: `<path/evidence, or not integrated>`.
- Build roots containing the port: `<exact list, or none>`.
- Explicitly excluded/untypable source: `<exact list and why>`.
- Affected existing canaries: `<commands/results; failures and limitations>`.
- Hardware/simulator execution: `<target, image revision, command/result; or not run>`.

Keep pure parsing and state transitions separate from hardware access. Mock runs and matching layout vectors prove neither firmware authority nor Cathedral lifecycle integration.

## Verification commands and results

Run from `<working directory>`. Record exact Cathedral and Omega commits, target/profile, command, result, and evidence for every claim (mark uncommitted work clearly).

| Check | Exact command | Environment / revision | Result / evidence and scope |
| --- | --- | --- | --- |
| Source/license/inventory review | `<command>` | `<pin>` | `<result>` |
| Fixture/vector validation | `<command>` | `<host/profile>` | `<result; no Omega-layout claim>` |
| Omega typecheck | `<command or unavailable>` | `<Omega revision/target>` | `<result or not run/blocker>` |
| Translated test execution | `<command or unavailable>` | `<Omega revision/target>` | `<result or not run/blocker>` |
| Omega layout/value comparison | `<command or unavailable>` | `<Omega revision/target>` | `<result or not run/blocker>` |
| Affected Cathedral canaries | `<command>` | `<revisions>` | `<result or not run/reason>` |
| Hardware/integration | `<command or not applicable>` | `<image/firmware/target>` | `<result or not run/reason>` |

List skipped or unavailable checks clearly. A passing check covers only what it actually ran—never promote uncompiled code to `typechecked` or `tested`.

# Port provenance workflow

`tools/ports/` holds host-side tooling for the [rust-osdev queue](../../TASKS_OMEGA_PORTS.md); none of it ships in Cathedral. The [porting policy](../../wiki/architecture/prior_art_and_hardware_facts.md) sets origin and authority rules, while source packages keep their normal owners.

The 2026-10-09 layout move placed kernel code under `source/kernel/` and drivers/libraries under `source/platform/`. Current inventories and build paths use those locations. Keep historical verification/receipt JSON verbatim: it binds old tool/build inputs (replaying requires the original commit and toolchain), while new runs should emit fresh receipts.

To start a port, copy [PORT.template.md](PORT.template.md) to `PORT.md` beside the target package. Define the exact upstream slice, inventory its files and public symbols first, use the full commit SHA, check licenses and notices at that commit, keep required texts, and link `THIRD_PARTY_NOTICES.md`. Document source maps, edited files, spec citations, deviations, tests, and authority boundaries.

Optional upstream checkouts live in gitignored `reference_code/rust-osdev/<project>/` for reading and host verification only (never vendored or depended on by Cathedral); checks requiring it fail clearly when missing. Updating a pin is its own reviewed change: re-check symbol coverage and licensing, refresh maps and vectors, rerun checks, and log any new blockers.

Ports advance through `inventoried`, `transcribed`, `typechecked`, `tested`, and `integrated` only with the evidence listed in the template. Record mixed per-file progress honestly rather than promoting a whole package from one small test. Unexecuted fixtures stay marked unexecuted, host/Rust/Omega/hardware checks stay distinct, untypeable packages stay out of production builds, and task checkboxes update alongside `PORT.md`.

Mark real compiler or language gaps with `PORT-BLOCKED[omega:<short-name>]: <required behavior>` and cite current Omega spec/code evidence; normal porting work and missing local setup are not language blockers.

## Inventory checks

Needs Python 3.9+ and Git (no third-party packages; use `python` instead of `python3` on Windows). Run from the repository root:

```sh
python3 tools/ports/inventory.py check tools/ports/fixtures/uefi-header.inventory.json --checkout reference_code/rust-osdev/uefi-rs --require-transcribed
python3 -m unittest discover -s tools/ports -p 'test_*.py'
```

`inventory.py snapshot --checkout PATH --revision FULL_SHA --url URL ROOT...` generates a deterministic `cathedral-port-inventory-v1` JSON candidate for review. Each `upstream.roots` entry names a tracked file or directory, and every Rust file under it must appear in `files`. The tool verifies HEAD and file SHA-256s against the pin and builds a lexical symbol index (declarations, private methods, public fields, reexports, enum/flag members) without expanding macros, resolving reexports, or evaluating cfgs—map generated APIs and implicit traits manually in `PORT.md`. A file hash alone never proves translation.

Every file and symbol carries a `disposition` (`pending`, `translated`, `omitted`, or `blocked`). Untranslated entries require a `reason`; translated entries require `targets` with repo-relative `path` and exact source `anchor` (a navigation check, not semantic proof). `--require-transcribed` rejects pending and blocked entries, while normal checks report counts. Omission reasons require review and never auto-approve dropping required behavior.

The header fixture exercises Cathedral's `EfiTableHeader` mapping (with renamed fields); it proves neither full UEFI coverage nor compiled ABI match.

## Layout and value vectors

`cathedral-port-vectors-v1` JSON stores `target` (`abi`, `pointer_bits`, `endian`), `provenance` (`kind`, `description`, `sources`), and nonempty `measurements`, each with `kind` and `value`:

- `size`, `alignment`, `offset`: nonnegative integer byte counts (alignment is a power of two).
- `value`: exact JSON integer (signed allowed, no floats).
- `bytes`: lowercase hex pairs in address order (for GUIDs/fixtures).

Use type/member names like `EfiTableHeader.crc32.offset`, sorted JSON keys, and a trailing newline. Always specify endianness and pointer width; never compare mismatched targets.

```sh
omega run --psi-work-budget 100000000 --run-directories-readonly tools/ports/fixtures::/in tools/ports/vectors/build.omg -- /in/uefi-header.vectors.json
omega run --psi-work-budget 100000000 --run-directories-readonly .::/in tools/ports/vectors/build.omg -- /in/expected.json --observed /in/omega-observed.json
```

The first command validates expectations and prints **Omega comparison NOT RUN**. The second requires identical target, names, kinds, and values; observed files must set provenance `omega-inspection` with full `compiler_revision` SHA and `artifact_sha256` from real compiler inspection (never copy expectations into observed output).

**Current state:** expectations and comparator work, but no current Omega inspection adapter exists because Omega dropped the old JSON dumps. No fake adapter is used; a future adapter must read real compiler inspection output before counting as ABI evidence. Reviewed expectations can still land under PORT-004.

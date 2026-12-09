# x86 empty page-table-page source canary

Review the detached UEFI x86-64 validators from the repository root with the pure-Omega [reviewer](reviewer/build.omg):

```sh
"$OMEGA_BIN" build --target linux_x86_64 --build-dir build/tools/x86-page-canary-reviewer tools/x86-empty-page-table-canary/reviewer/build.omg
./build/tools/x86-page-canary-reviewer/omega-program review "$(pwd)" "$OMEGA_BIN" uefi_x86_64 -
```

This copies the validation directory byte-for-byte into a temporary package and imports the real hardware facts and x86-64 paging geometry. Replace `-` with `linux_x86_64` on Linux x86-64 to run the binary in both native code and Psi: it accepts a clean 512-entry page, flips only the last entry's execute-disable bit, and verifies rejection. Omega checks the address, walk, single-page, and four-image validators without the boot interrupt provider.

This harness verifies Cathedral's bootstrap page-table policy for the 4-level, 48-bit canonical QEMU/UEFI-x64 profile (LA57 off, 9-bit indexes at shifts 39, 30, 21, and 12 over 4-KiB pages):

- **Canonical virtual address:** accepts only `0x0000000000000000..=0x00007fffffffffff` or `0xffff800000000000..=0xffffffffffffffff`, keeps the raw address, and extracts four 9-bit indexes plus the 12-bit offset; a pure validator recomputes them to catch drift.
- **Physical frame & detached PTE:** accepts only 4-KiB-aligned bases inside 52-bit physical space, extracts the 40-bit PFN, and builds a 64-bit PTE from caller-supplied fields without interpreting `page_size_or_pat` or choosing link/leaf roles; a companion validator rechecks alignment, range, and PFN while ignoring all thirteen other fields.
- **4-level walk, role & endpoint validators:** records the canonical split plus four steps (`pml4`, `pdpt`, `pd`, `pt`), each holding aligned table address, index, 8-byte entry address, and entry. The walk validator replays all indexes, entry addresses, PFNs, and three upper-to-lower links without reading `present`, `page_size_or_pat`, or permissions. The role validator then requires present non-large PML4/PDPT/PD links and a present PT leaf (leaving PT bit 7 as caller PAT data). The endpoint validator checks that the requested virtual base equals the canonical address with zero offset and the physical base equals the PT target.
- **Zero-page & single-entry image validators:** each 512-entry page is checked with a decreasing-fuel loop. The empty-page scan requires all fourteen fields of every slot to be zero; the single-entry scan pairs a page with a walk step (entered via explicit parenthesized call syntax), replays step geometry, requires a present entry matching all fourteen fields at its index, and requires exact zero in the other 511 slots—rejecting the entire image on any mismatch.

The harness also compiles the imported x86 page-table core through a minimal macOS ARM64 root and executes that smoke binary to test native lowering separately.

Run:

```sh
tools/x86-empty-page-table-canary/run.sh
```

Set `OMEGA_BIN` to choose a compiler; otherwise the script uses `omega` on PATH, `../Omega/target/debug/omega`, or builds that sibling with Cargo.

Every validator here checks plain pre-construction data only—`ZeroConsistent` is not a sealed capacity or installable table, and this 4-level profile does not claim all x86-64 CPUs lack LA57. None of these checks chooses a virtual layout, large-page rule, or permission policy; none proves that any table, frame, or mapping exists; and none grants `Extent`, placement, page-table write, TLB, CR3, machine-control, installation, or teardown rights. Later providers must rebind validated addresses and PFNs while holding real physical and mapping authority.

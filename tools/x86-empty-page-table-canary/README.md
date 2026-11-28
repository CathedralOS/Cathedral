# x86 empty page-table-page source canary

To review the current detached validators for UEFI x86-64, run this from the
repository root:

```sh
python3 tools/x86-empty-page-table-canary/review.py --compiler /path/to/omega
```

The review copies the production validation directory byte for byte into a
temporary package under the checkout and imports the real hardware facts and
x86-64 paging geometry. Pass `--exercise-host linux_x86_64` on a Linux x86-64
host to execute the retained candidate in native code and Psi. The fixture
accepts the clean 512-entry page, sets only the final entry’s execute-disable bit,
and requires the validator to reject it. Omega checks the address, walk, single-page and
four-image validators independently of the boot interrupt provider.

This compile-only harness checks Cathedral's first source-owned bootstrap
page-table policy and state. The QEMU/UEFI-x64 profile explicitly selects the
baseline four-level, 48-bit canonical-address regime with LA57 disabled: four
9-bit table indexes at shifts 39, 30, 21, and 12 over 4-KiB pages. One ordinary
address helper accepts only `0x0000000000000000..=0x00007fffffffffff` or
`0xffff800000000000..=0xffffffffffffffff`, retains the original address, and
derives the four bounded indexes plus its 12-bit page offset. A separate pure
validator accepts an ordinary retained decomposition only when the address is
canonical and all four indexes and the offset exactly match those same shifts
and masks. An ordinary physical-frame helper separately accepts only a
4-KiB-aligned base inside the 52-bit physical-address envelope, retains that
address, and derives its bounded 40-bit PFN. An ordinary PTE composer then
binds those address bits while
requiring the caller to supply every other field in the complete 64-bit entry
schema; it does not interpret the role-dependent `page_size_or_pat` bit or
select leaf/link policy. A companion validator accepts a retained detached PTE
candidate only when its address remains aligned and in-range and its PFN still
matches; it deliberately ignores all thirteen non-address fields. One ordinary
four-level walk descriptor then retains the validated virtual decomposition and
four named numeric steps (`pml4`, `pdpt`, `pd`, and `pt`). Each step records an
aligned table-page address, its bounded index, the exact 8-byte entry address,
and one detached address-bound entry. Its validator recomputes all four indexes,
all four entry locations and PFNs, and the three numeric links from each upper
entry target to the next retained table page. It does not interpret `present`,
`page_size_or_pat`, permissions, or any other role-specific entry field. A
separate role validator consumes only a numerically consistent descriptor,
requires present non-large-page PML4/PDPT/PD links and a present PT leaf, and
returns that exact descriptor unchanged. The PT entry's role-dependent bit
remains caller-supplied PAT data, and every other permission/cache field stays
uninterpreted. A following endpoint validator retains one requested virtual
page base and physical frame base beside the descriptor. It accepts only the
role-consistent descriptor, requires the requested virtual address to equal its
retained canonical address with exact zero page offset, and requires the
requested physical address to equal the PT entry's retained target. Success
returns both endpoint values with the role-validated descriptor. One
ordinary page candidate remains exactly 512 existing 8-byte x86 PTE values. A
checked decreasing-fuel scan visits all 512 slots and accepts only when every
one of the fourteen PTE fields has exact zero
encoding. Success returns the complete runtime-relevant candidate; a dirty slot
rejects the whole page, and no partial result escapes. A separate final-image
validator pairs one page with one retained numeric walk step, replays that
step's table/entry-address/PFN geometry, and requires its selected entry to be
present. It enters the scanner through explicit parenthesized value-call syntax
rather than a named state-transition spelling. Its checked 512-slot scan
requires exact equality across all fourteen
PTE fields at the retained index and the existing exact-zero policy everywhere
else. Any drift rejects the whole image; success returns the exact step and
complete page unchanged. The harness also compiles the complete imported x86
page-table core through a minimal macOS ARM64 hard root and executes that smoke
image, pinning native lowering independently of the structural reports.

Run:

```sh
tools/x86-empty-page-table-canary/run.sh
```

Set `OMEGA_BIN` to test with a specific compiler binary. Otherwise the harness
uses an installed `omega`, a built sibling `../Omega/target/debug/omega`, or
builds that sibling with Cargo, in that order.

`ZeroConsistent` is ordinary pre-construction policy data, not a sealed empty
capacity or installable table. The selected four-level profile is Cathedral's
first bootstrap policy, not an assertion that all x86-64 targets lack LA57. It
chooses no virtual layout, large-page policy, hierarchy page count, physical
frame, or mapping. It binds no pre-reserved storage and grants no `Extent`,
placement, page-table mutation, TLB, machine-control, installation, or teardown
authority. Canonical address indexes are numeric walk coordinates only; they do
not prove that a hierarchy, mapping, or address-space claim exists; successful
revalidation adds only numeric consistency. Physical frame geometry is likewise
only a numeric candidate: a later provider must
rebind the same address and PFN while holding the exact physical source and
mapping authority. Successful detached-PTE revalidation adds only numeric
address/PFN consistency. It makes no claim that the remaining supplied bits
form a valid leaf or hierarchy link and grants no installation reach.
Likewise, a numerically consistent walk descriptor proves only that its retained
coordinates can replay one four-level sequence. It does not prove that any
table or target exists, that an entry is present, that the sequence is a valid
hardware translation, or that Cathedral owns or may access any named address.
Role consistency adds only the selected 4-KiB walk's present/link-versus-leaf
bit policy; it still grants no backing, mapping, placement, TLB, installation,
CR3, or machine-control authority.
Endpoint consistency likewise records only numeric intent. It chooses no
identity or higher-half layout and grants no Extent, hierarchy-page, mapping,
backing, placement, TLB, installation, CR3, or machine-control authority.
Single-entry image consistency likewise validates ordinary data only. It does
not prove that the page exists at the retained table address, that it was
derived by mutating a qualified zero page, or that Cathedral may place, map, or
install it.

# x86 page-table policy field canary

The canonical PTE schema remains in `source/platform/drivers/facts/paging/x86_page_table_entry.omg`.
Its stateless policy now lives in `x86_page_table_layout.omg`. This canary demands
all fourteen field projections on the canonical schema through its actual
policy. `check-schema/build.omg` (run via `omega run`) audits the field order, all 64 requested bit
positions, eight-byte size and eight-byte alignment.

```sh
omega run --psi-work-budget 100000000 tools/x86-page-table-layout-canary/check-schema/build.omg
```

The canary imports the current hardware-facts package and applies its policy
to the record declared by that package. On Omega `115110a7f277`, the byte-position
audit passes and the compiler stops at its fixed-layout validator with
`Bits has no established fixed-field validation`. Native packed projection
remains open. The existing numeric codecs exercise the semantic record
independently of projection and hardware access.

The [page-entry codec fixture](../boot-harness/page-entry-codec/main.omg) checks
the high execute-disable bit, the frame number and the low flag fields. It
round-trips zero, all ones and alternating bit patterns. Run it independently
of the packed layout check:

```sh
project=tools/boot-harness/page-entry-codec
omega packages update --project "$project" --target linux_x86_64
omega run --target linux_x86_64 "$project/build.omg"
omega build --target linux_x86_64 --build-dir build/page-entry-codec "$project/build.omg"
build/page-entry-codec/omega-program
```

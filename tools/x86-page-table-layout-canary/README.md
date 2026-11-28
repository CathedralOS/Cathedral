# x86 page-table policy field canary

The canonical PTE schema remains in `source/platform/drivers/facts/x86_page_table_entry.omg`.
Its stateless policy now lives in `x86_page_table_layout.omg`. This canary demands
all fourteen field projections on the canonical schema through its actual
policy. `check-schema.py` audits the field order, all 64 requested bit
positions, eight-byte size and eight-byte alignment.

```sh
OMEGA_BIN=/path/to/omega tools/x86-page-table-layout-canary/run.sh
```

The canary imports the current hardware-facts package and applies its policy
to the record declared by that package. On Omega `115110a7f277`, the byte-position
audit passes and the compiler stops at its fixed-layout validator with
`Bits has no established fixed-field validation`. Native packed projection
remains open. The existing numeric codecs exercise the semantic record
independently of projection and hardware access.

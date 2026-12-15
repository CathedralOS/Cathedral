# Declared services

Start at [main.omg](main.omg). `decode` validates the complete bounded record;
`bind` matches up to four typed `Import` records against an owner's offered mask.
[types.omg](types.omg) owns the boundary values. Matching returns a `Binding`:
success and the matched mask, malformed declaration, missing required interface,
or incompatible required version. Refusals retain the relevant contract ID;
they publish no binding.

Decoding descends into [record.omg](record.omg) for the header, all active entries
and unused zero padding. Its initialized 168-byte input and explicit length cover
the existing 144-byte `CTHIMP01`/`02`/`03` records and 168-byte `CTHIMP05` profile.
Other lengths and versions refuse. The header constants encode those ASCII names
as little-endian words. Broker startup, channel/descendant demand and optional
page/surface demand are decoded metadata, never authority. Reserved bits, excess
entries, non-boolean required flags, malformed intervals and duplicates refuse.
Only use the output when `decode` returns true, and only its first `count` entries.

This mirrors the bounded Rust reference's common contract in
[imports.rs](https://github.com/CathedralOS/Cathedral/blob/103c46f0cfe572ea984cf2e5cd2110105c72985d/source-rs/platform/contracts/imports/imports.rs).
Known interfaces currently have version 1. Unknown optional interfaces remain
absent; unknown required interfaces refuse. A composite mask is not an interface
identity. Duplicate identities and invalid version intervals are malformed.
Matching keeps the reference's ordered refusal behavior; image decoding validates
all declaration syntax separately before admission.

This package has no distribution dependency, process identity, allocation or
endpoint lookup. A matched bit says only that the supplied offer satisfies that
declaration. Actual authority and provider behavior remain separate. The API uses
typed records; the stock matrix's temporary native packet is not this contract.

The [capability request rules](../../../../wiki/spec/execution/components_and_matrices.md#capability-requests)
also cover requests made after startup. The `required` bit governs launch
admission. It encodes neither prompt timing nor a user's approval.

The stock Matrix offers interaction and storage, and workspace or user slots may
also offer playback (contract 32, version 1). A playback grant authorizes stream
operations on the existing broker connection. Brokered startup may additionally
offer input production. Capture is available through other hosts. Programs
without a declaration keep their original two required interfaces. See the
[stock import policy](../../../distribution/matrix/service/children/launch/imports.omg).

Service record discovery starts at [image.omg](image.omg). `begin_image` and
`advance_image` request bounded byte spans from one immutable image, then return
absent, found or malformed. The caller supplies each requested span exactly.
Terminal scans refuse further replies.

For [CTHIMG01](../../../kernel/contracts/executable.omg) the first read
establishes the target, ABI, stack and both region bounds. A second read
at the start of the read-only region identifies the mandatory record.
The owner reads the full declaration from that same image. A missing
record or one extending into passive artwork fails discovery.

For ELF the scanner checks the ELF64 header and
the complete table of at most 16 program headers, inspecting read-only load
segments for a supported record and noting the stack size a `PT_GNU_STACK`
header declares, which a funder reads from the scan beside the record. Unknown
versions, duplicate records, truncated ranges and overflow refuse, including
bad segments after an earlier match. This is declaration discovery, not the
kernel's executable validation.

The [manifest tool](../../../../tools/omega-user/manifest/build.omg) encodes
the declaration. The Matrix supplies checked reads from the sealed mapping.
Its [declaration adapter](../../../distribution/matrix/process/children/declaration.omg)
unpacks bytes and publishes metadata only after full validation. Discovery does
not substitute for content validation. Host tests in
[matrix-policy-test](../../../../tools/omega-user/matrix-policy-test/main.omg)
verify versions, optionality, duplicates, unknown identities, record forms,
truncation, metadata, ELF boundary failures, and reply sequencing. This is
implementation evidence for the existing bounded protocol, not a new manifest format.

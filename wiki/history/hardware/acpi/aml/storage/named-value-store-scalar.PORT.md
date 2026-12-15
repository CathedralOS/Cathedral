# Scalar named Store and destination admission

The later [zero-length Buffer conversion extension](zero-buffer-store.PORT.md)
admits Integer/String stores into existing empty Buffers. The profile and
source-bound receipts below record this earlier milestone, before that extension.

The receipts below are historical milestone evidence. The later
[equal-extent Buffer extension](named-buffer-store.PORT.md) changes two
object-source self-store exclusions and supplies a new regression receipt;
scalar conversion and direct admission semantics are unchanged.

Historical scalar milestone: tested at the canonical repository path with 504 checked behavior/control pairs and six constant pairs; the exact-input verifier and inventory audit passed at that checkpoint.

The existing `named_value_store::store_value` direct-object API retains its destination-first admission, source conversion, failure atomicity, and local Buffer exclusions. This extension adds `store_integer(input, length, unit, store, destination, number, size)` for an already-evaluated unsigned scalar without a fabricated source slot or temporary ObjectStore. IntegerSize normalization happens inside this entry. The existing canonical ImplicitResult and private publisher perform the final typed publication; there is no second Value representation or new byte arena.

`admit_destination(input, length, unit, store, destination)` returns failure-first `DestinationResult::Failure(ConversionFailure)` or `Target(ConversionTarget, extent)`. It checks bounded object count/direct ID, fixed destination kind, and complete canonical String/Buffer backing. Integer extent is zero; String/Buffer extent is the admitted existing byte length. An empty Buffer is a valid observed destination: the positive-extent conversion profile rejects the subsequent scalar Store with Bounds. Admission does not resolve references or establish a name binding, writable authority, or future validity. Both public writers call admission on the current store themselves; neither accepts a caller's Target result as evidence.

Scalar conversion composes `integers::normalize`, `implicit_strings::from_integer`, and `conversions::integer_to_buffer`/`mid`. Existing Integer targets receive the normalized number. String targets receive fixed-width 8/16 uppercase hexadecimal characters. Buffer targets retain their positive extent, truncating or zero-padding the normalized little-endian scalar. Each success resets the destination's inactive/unused byte storage exactly as the existing publisher specifies and retains object identity, links, namespace metadata and all other slots. Failure performs no writes. There is no source ID admission for this scalar API, so a one-object/full store needs no extra capacity and unused source/storage metadata cannot affect an Integer target.

The primary relationship remains ACPI 6.6 [implicit result conversion](https://uefi.org/specs/ACPI/6.6/19_ASL_Reference.html#implicit-result-object-conversion) and [Table 19.7](https://uefi.org/specs/ACPI/6.6/19_ASL_Reference.html#data-type-conversion-rules). This is partial composition alongside pinned rust-osdev/acpi `257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5`, `src/aml/mod.rs:2406 do_store` and `src/aml/object.rs:317 replace_with_implicit_casting`; all 158 aggregate inventory anchors remain pending. MIT OR Apache-2.0 notices remain in the source and existing repository licenses. Raw pin conversion/resizing differences retain the earlier public named Store evidence; this extension adds no new public Rust execution claim.

The suite retains the original 305 cases and generated behavior bodies, adds 143 scalar cases and 53 direct admission cases, then adds three explicit object-source re-admission cases. Changed metadata after successful admission is tested for both writers. Both widths, all target kinds, Source/Owned backing, extents 0/1/3/4/5/8/9/256, high-bit/MAX values/IDs/counts, unsupported wrappers, malformed backing, aliases, a scalar snapshot from the destination, no-allocation/full-capacity behavior, and default failure are covered. The independent Python oracle and complete ObjectStore checks retain all 16,384 bytes, object payloads/links, entries/Path tails and counts. Six bounded const pairs include the original three and one new scalar case for each target type; const checks retain full metadata and per-block byte sentinels under the fixed evaluation budget.

The final canonical run took 843.156 seconds wall time (1526.407 seconds checked-batch elapsed sum), with maximum evaluator fuel 516854. The earlier isolated scratch run also passed all 504 pairs and six const pairs. All 17 unchanged production/build dependencies and the two retained baseline fixture files match canonical bytes.

Tools bind exact execution root/build text/hash, all used production/build and baseline/current fixture inputs, generated bodies and immutable compiler/runner binaries. The eight-pair receipt retained only under `/tmp/cathedral-acpi-named-value-store-scalar-20260920/tools/ports/acpi/aml/named-value-store-scalar/smoke.json` is historical scratch evidence before three additional re-admission fixtures and baseline-list verification; it is not the final current-hash receipt. No native Omega, hardware, target dispatch, Local/Argument, field, source-reference evaluation, or opcode retirement behavior is added here.

For the subsequent generic integration, the reviewed plan is a distinct StoreNamed action, an Operand adapter preserving transparent versus explicit references, and unchanged Local/Arg/CopyTo routing. Root chose five unit ExecutionOutcome cases Bounds/Empty/Encoding/Overflow/ReferenceCycle, with the other four ConversionFailure cases mapped to existing matching outcomes. That integration is now implemented separately in
[the generic executor](../../interpreter/execution/named-store.PORT.md); the receipts
here remain the scalar milestone evidence.

The prior 305-pair/297-public-observation source closures are retained in the [historical archive](https://github.com/CathedralOS/Cathedral/blob/f44fa2571184605842b40e997c5cc015eda2bc39/tools/ports/acpi/aml/named-value-store-scalar/history/README.md). Its 61-file integrity check passes; this is historical input verification, not fresh execution of those old receipts.

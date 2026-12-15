# Firmware compatibility

Cathedral supports machines that meet a published platform profile. Booting
through the [standard UEFI entry](uefi_entry_handoff.md) alone does not
qualify a machine. A new machine can still depend on legacy firmware behavior.

## AML is optional userspace compatibility

The kernel must establish memory management, scheduling, IPC and the initial
userspace program without an AML interpreter. This includes the firmware
entry and handoff. A platform that cannot reach this point needs an
independent bootstrap implementation before Cathedral can support it.

Boot may read fixed ACPI tables, validate table envelopes and retain bounded
copies for subsequent grants. It must not decode AML declarations, build a
namespace, evaluate methods or depend on a firmware method result for startup.

The boot composition may include an ACPI compatibility driver as an ordinary
userspace program. It can arrive in the boot bundle before persistent storage
is available. The owner selects its image, budgets and explicit grants. A
profile that needs no AML can omit the program entirely.

- A table copy conveys information only. Firmware addresses, resource
  declarations and method results never confer hardware authority. Grant
  access to the minimum required data and operations independently.
- Operation Region access requires a separately authorized provider or
  hardware grant. Refuse unsupported operations. No implicit physical memory,
  port, controller or interrupt access follows from loading a table.
- Native and compatibility drivers expose the same Cathedral operations to
  their consumers. Platform clients need no AML paths, method names or
  interpreter handles. Only the driver boundary handles firmware details.
- Treat a failed driver or an unsupported method as an unavailable feature.
  A missing required feature fails qualification for that profile. Keep
  unsupported optional features isolated and preserve the native boot path.
  Do not retry in the kernel or broaden authority for compatibility.

The [Q35 example](../../architecture/platform/firmware.md#optional-acpi-compatibility-driver)
uses a read-only snapshot and returns an interrupt number as an observation.

## Resolving AML compatibility questions

Implement the ACPI specification where it defines the behavior. Where it
leaves observable AML behavior ambiguous, follow ACPICA by default. Keep
the interpreter in Omega. Record the reference version, inputs and observed
outputs and test the same cases in Cathedral. The original Rust port remains
useful comparison evidence.

Compatibility never authorizes hardware access, relaxes validation or
increases an execution, storage or allocation limit. If the reference
behavior cannot be provided within those bounds, refuse the operation.
Escalate a discrepancy to the owner only if supporting it would require a
change to Cathedral's authority model or architectural guarantees.

### Store into an ordinary named Buffer

Validate the destination and the full source before publishing a change.
Keep the destination object identity, including through aliases. Apply
these rules equally to table-backed and owned bytes.

- For a Buffer source, retain a nonempty destination's length. Copy the
  prefix that fits and zero-fill the rest. An empty destination adopts
  the source length.
- For a String or Integer source, retain the existing destination length,
  including zero. An empty String clears every byte in that length.

These rules apply to named `Store`. Explicit `ToBuffer` and hardware field
writes have their own contracts. On failure leave the destination unchanged.

ACPICA 20250404 produced these results for ordinary named Buffers.
The [Omega method tests](../../../tools/checks/acpi/method/objects/named_buffer_store.omg)
exercise the same cases at both AML integer widths.

| Source | Initial destination | Result |
| --- | --- | --- |
| Buffer `11 22` | Four bytes | `11 22 00 00` |
| Buffer `01 02 03 04` | Two bytes | `01 02` |
| Buffer `11 22` | Zero bytes | `11 22` |
| Empty String | `AA BB CC DD` | `00 00 00 00` |

See [ACPI 6.6 conversion rules](https://uefi.org/specs/ACPI/6.6/19_ASL_Reference.html#data-type-conversion-rules)
and [ACPICA's Buffer copy](https://github.com/acpica/acpica/blob/R2025_04_04/source/components/executer/exstorob.c).

## Native ACPI identity

The platform adapter selects the profile before evaluating firmware AML and
keeps its answers stable for that namespace. The generic interpreter supplies
no OS identity or interface list of its own.

- `_OS` identifies the native system as `"Cathedral"`.
- `_OSI` answers true only for an exact interface group that the profile
  explicitly supports and has verified. Unknown strings and bare OS names,
  including `"Cathedral"`, receive false. Firmware authors should query the
  behavior they need.
- A vendor label in an interface group describes a compatibility claim.
  Approving one group implies no other versions. Each approval must name
  the behavior Cathedral implements and provide evidence for it. Reaching
  a working firmware branch alone is insufficient.

See [ACPI 6.6, sections 5.7.2 and 5.7.3](https://uefi.org/specs/ACPI/6.6/05_ACPI_Software_Programming_Model.html)
for the distinction between interface support and OS identity.

## Hardware qualification

Qualify the features required by the profile using its declared answers.
If a required device only works when firmware sees a foreign OS identity or
an unsupported interface claim, the machine fails native qualification.
Report the affected feature. Do not retry initialization under another name.
An unavailable optional device need not disqualify the rest of the machine.

A separately selected compatibility profile can carry a documented,
machine-specific adaptation. Record the affected hardware and firmware,
the exception and its test evidence. Such an exception cannot change native
defaults or qualify a machine as native. This decision approves no foreign
identity overrides and sets no hardware age cutoff.

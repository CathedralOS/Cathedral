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

The [Q35 example](../../../source/platform/drivers/firmware/acpi/README.md)
uses a read-only snapshot and returns an interrupt number as an observation.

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

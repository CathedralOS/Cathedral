# Firmware compatibility

Cathedral supports machines that meet a published platform profile. Booting
through the [standard UEFI entry](uefi_entry_handoff.md) alone does not
qualify a machine. A new machine can still depend on legacy firmware behavior.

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

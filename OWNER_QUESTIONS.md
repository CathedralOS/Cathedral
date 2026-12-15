# Owner questions

Only unresolved owner-level Cathedral semantic, compatibility, architecture,
or trust decisions belong here. Settled decisions live in the
[specification](wiki/spec/README.md); implementation work and deliberately
deferred research do not.

Before adding a question:

1. Name the concrete product or implementation requirement that is blocked.
2. Cite the specification owners and machine-readable contracts checked and
   found silent.
3. Separate the owner choice from ordinary engineering or extraction work.
4. State the viable choices, their invariant and compatibility consequences,
   and a recommended answer.

A missing specification page is not by itself an owner question. Neither is an
implementation difficulty. Record design conflicts and oddities as they are
encountered when they expose an owner choice affecting an active requirement
or architecture boundary. Ordinary documentation corrections can be fixed
directly; recommendations here remain proposals until accepted.

Questions are a mutable decision queue, not stable contract identities. Code,
tests, and settled documentation must cite the specification clause produced by
the answer rather than an owner-question number. Resolving a question updates
the specification and affected source contracts in the same change, then
removes the question. Git retains the discussion history.

Existing `Key Questions` and `Open Questions` in design chapters are design
inventory. They are not automatically owner questions under this narrower
standard.

## Open questions

### Where does the first Omega-authored UEFI provider obtain its authority?

The [firmware plan](wiki/boot/01_firmware.md#external-and-cathedral-authored-firmware)
calls for a reference board and the same Cathedral EFI binary on both
providers. The [entry contract](wiki/spec/boot/uefi_entry_handoff.md#authored-and-external-firmware-providers)
requires the authored provider to hold the exact resources it hands off.
The [root contract](wiki/spec/resources/root_extent.md) governs the
receiving kernel after exit. The [calling policy](source/contracts/uefi/calling/entry.omg)
and [boot-service bindings](source/contracts/uefi/firmware/boot_services.omg)
describe EFI application entry and calls. None names the earlier principal
trusted to supply RAM, the executing firmware image and stack, board
description and boot-device access to the firmware itself.

- **Start at virtual board reset.** Specify the QEMU q35 reset state and
  machine model as the external premise. Omega owns the transition to
  long mode, RAM discovery and board initialization. This keeps other
  firmware out of the reference boot but requires a checked reset target
  and explicit platform resource contracts.
- **Start after a separately trusted board initializer.** Define its exact
  image identity, entry, grants and retained ranges. This permits an earlier
  test of Omega's EFI services, with the initializer still trusted for RAM
  and device custody. A program launched by OVMF still depends on OVMF.

**Recommendation.** Use q35 reset for the independent reference boot.
Keep any staged initializer run separately identified in test results.
Both options must enter the unchanged EFI image through its standard ABI.
Numeric addresses, copied tables and direct semantic calls cannot establish
the initial authority or qualify that physical entry.

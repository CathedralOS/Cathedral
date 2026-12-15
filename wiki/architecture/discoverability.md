# Discoverability architecture

Start with [the three owners](../../source/README.md). The [repository layout](repository_layout.md)
explains dependency direction. For a specific code path, enter through the
event that starts the work.

| Event | First decision | Next owner |
| --- | --- | --- |
| Firmware enters the kernel | [Check the system table](../../source/kernel/boot/uefi/main.omg) | [Firmware discovery](../../source/kernel/boot/uefi/firmware/firmware.omg) |
| A task traps | [Trap entry](../../source/kernel/boot/uefi/runtime/interrupts/traps.omg) | [Execution](../../source/kernel/boot/uefi/runtime/execution/session_loop.omg) and [core policies](../../source/kernel/core/README.md) |
| The stock bundle starts | [Boot Matrix](../../source/distribution/matrix/boot/README.md) | [Provider and session admission](../../source/distribution/matrix/boot/process/admission/admission.omg) |
| A user signs in | [Session](../../source/distribution/desktop/session/README.md) | [Seat selection](../../source/distribution/matrix/process/program/seat.omg) |
| A Matrix takes a turn | [Process](../../source/distribution/matrix/process/program/main.omg) | [Owner commands](../../source/distribution/matrix/process/program/commands.omg) or [child launch](../../source/distribution/matrix/process/children/launch/launch.omg) |
| An app receives a result | [Notes completion](../../source/distribution/applications/notes/app/main.omg) | [Resume the session](../../source/distribution/applications/notes/app/session/session.omg) or [handle storage failure](../../source/distribution/applications/notes/app/storage/storage.omg) |

## Crossing a build boundary

A native entry can be deliberately small. In the [installed Matrix](../../source/distribution/matrix/native/main.omg),
`omega_app_step` calls `Program::run`. Open the [sibling build plan](../../source/distribution/matrix/native/build.omg).
Its `select_provider` binds `Program` to `component_main::ProgramProvider`.
Follow the `component` dependency to [process/program/main.omg](../../source/distribution/matrix/process/program/main.omg).
The [session build](../../source/distribution/desktop/session/native/build.omg)
selects a different provider from the same package. This is where a reader
can tell which implementation actually runs.

## Crossing a process boundary

A send ends the local call chain. Show the [shared protocol and receiving
service](../../source/platform/services/README.md) together. Follow the
[composition](../../source/distribution/profile.json) and [supervisor](../../source/distribution/matrix/boot/README.md)
to understand who connected them. Use links or short comments across the
boundary so documenting a peer never creates a reverse package dependency.

## Review each descent

Open a folder without its parent in view. Can you tell what it owns, how
work arrives, and which file makes the first decision? Follow one branch
and one failure back to the caller.

- Show real sequencing or dispatch at one level of detail. Keep authority
  checks, safety order, cleanup and rollback visible where the decision is made.
- Give a subsystem a recognizable entrance near the code it coordinates.
  A small leaf can expose its public operation directly. Remove chains of
  pass-through wrappers.
- Use names that say what state or behavior belongs here. Keep a uniform
  catalog of independently chosen commands, probes or drivers together.
  Split mixed responsibilities when readers have to reconstruct the groups.
- Keep domain decisions in named state and outcomes. Confine raw slots,
  numeric tags and conversion to the transport or ABI boundary.
- Keep the live entry obvious alongside test adapters and historical records.
  When a route moves, update the caller, the destination and the map together.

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

### May a host issue the native kernel gate to a Cathedral process?

Running the installed Colors startup, wait and cleanup code unchanged on
Linux requires a provider for the caller's gate. The
[isolation contract](wiki/spec/execution/isolation.md) requires hardware
separation for independent programs. [Matrix delegation](wiki/spec/execution/components_and_matrices.md)
sets their authority ceiling. Neither assigns issuance to a foreign host.
The [runtime](source/platform/libraries/user-runtime/kernel.omg) gives the
three `KernelIssued` domains no source construction routes. The
[runtime build](source/platform/libraries/user-runtime/build.omg) binds the
native tables, and [Colors](source/distribution/applications/colors/native/build.omg)
selects that provider. A shared gate also carries no mutable hosted session.

I recommend keeping native issuance exclusive to installed startup. Allow
source-level hosts to own a separate process state and test at service
boundaries, as in the [Colors test](tools/hosted-colors/README.md). This
preserves the native ABI and leaves gate-dependent paths to guest tests.
If unchanged clients must run under a host, the alternative is a separately
admitted launcher with an explicit contract for binding each process to its
table, authenticating calls, isolating mappings and retiring authority.
That extends the trusted computing base and needs a compatibility rule for
which client images the host can accept.

### Which actions should the seat offer after the live root Matrix exits?

The [session loop](source/distribution/desktop/shell/process/session.omg)
detects root exit, stops playback, retires storage and admits a display for
the static `SESSION ENDED` / `PLEASE RESTART` screen. The
[live recovery test](tools/boot-harness-rs/qemu-runner/qmp_desktop_live_recovery.omg)
checks that screen after a root failure. A new session can reopen persisted
state. Unsaved drafts held by the old session may already be lost.

The [seat specification](wiki/spec/human_surface/compositor_and_seat.md)
requires a protected recovery path and leaves restart policy open. The
remaining decision concerns the controls and disclosure on the terminal screen.

- **Recommended:** Explain the possible loss of drafts and offer a protected
  return to sign-in. Start a new session only on explicit user action.
- Automatically relaunch once, disclose that a new session has started and
  fall back to the terminal screen on another exit.
- Keep the current static terminal screen and require an external restart.

### Which length should an existing named AML Buffer keep on a Buffer-to-Buffer Store?

ACPI-005 can currently store a Buffer into another Buffer of equal length.
ACPI 6.6 specifies type-matched copying, but its conversion table has no
same-type Buffer row. The pinned Rust interpreter adopts the source length.
The bounded Cathedral implementation rejects unequal lengths before publishing
any change. [Specification and source comparison](source/platform/libraries/acpi/aml/named-buffer-store.PORT.md#extent-decision-still-open)

I recommend matching ACPICA for ordinary named Buffers. Keep a nonempty
destination's length, truncate or zero-pad the copied bytes, and let an empty
destination adopt the source length. ACPICA 20250404 copied two bytes into
four as `11 22 00 00`, copied four into two as `01 02`, and grew an empty
destination to `11 22`. Adopting the source length for every copy would
instead match the Rust pin. The choice changes what a later SizeOf or Index
can observe through an alias to the destination.

### What should Store of an empty AML String do to a nonempty named Buffer?

ACPI 6.6's String-to-Buffer conversion describes both a zero-length result
for an empty String and truncation or zero-padding to the length of an
existing Buffer. Cathedral currently returns Empty for this combination.
Its explicit ToBuffer operation has separate target semantics.
[Conversion rules and existing behavior](source/platform/libraries/acpi/aml/zero-buffer-store.PORT.md)

I recommend preserving the destination length and clearing its bytes.
ACPICA 20250404 stored an empty String into a four-byte named Buffer holding
`AA BB CC DD` and returned `00 00 00 00` at length four. Giving the
empty-String rule precedence would leave a zero-length Buffer at the same
object identity. The two choices differ for existing field offsets and
subsequent SizeOf results.

### Which compatibility claims may Cathedral firmware clients make through `_OS` and `_OSI`?

The AML library creates the five standard namespace scopes. The pinned Rust
constructor also installs a legacy OS name and a native method that answers
selected operating-system and feature queries. Those answers can select
different device initialization paths in firmware. The port excludes OS
impersonation as a default. The firmware boot specification and ACPI partition
contract assign platform policy separately and specify no approved identity
or interface list. [Firmware boot](wiki/boot/01_firmware.md) · [ACPI partition contract](source/platform/libraries/acpi/partitions.json) · [Compatibility policy](source/platform/libraries/acpi/PORT.md)

Should all supported platforms use a single published interface list, or may
a selected platform profile supply a reviewed list and a legacy identity for
that platform? A common list gives firmware consistent branch selection.
Per-platform lists can support machines that select initialization paths by
identity, and require evidence for every advertised interface. The recommended
choice is a reviewed per-platform list with an explicit opt-in for a legacy
identity. The library can continue parsing tables while this decision is open.
[Predefined namespace boundary](source/platform/libraries/acpi/aml/PORT.md#constructing-namespace-names-and-entries)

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

### Who owns post-exit reads of the installed kernel image?

The [live image check](source/kernel/boot/uefi/lab/memory/image_policy.omg)
reads the relocated PE header after exit to check section permissions. The
[image root](wiki/spec/resources/root_extent.md) is occupied and read-only.
The [page test](source/kernel/boot/uefi/lab/memory/page.omg) also exercises
the firmware observation policy while keeping a typed resident live.

[Omega's memory contract](https://github.com/CathedralOS/Omega/blob/f4935e5f837/wiki/spec/resources/memory.md)
preserves access rights. Its [table view contract](https://github.com/CathedralOS/Omega/blob/f4935e5f837/wiki/spec/build/foreign_storage.md#freestanding-table-views)
pairs admitted backing with a Build-selected profile. The current
[BackedRange](https://github.com/CathedralOS/Omega/blob/f4935e5f837/source/library/core/memory/backing.omg)
requires a read-write region. Neither a read-only image nor a live resident
can supply that witness. Creating a second overlapping claim or widening
access would violate the contract.

**Recommendation.** Keep the read in Omega's checked view path. Add shared
observation over borrowed read-only backing and compatible live residents,
with the existing Build-selected profile and domain checks. Bind the loan
to the owner, check bounds and alignment, and deny mutable projections.
This keeps the trust boundary unchanged and needs Omega work.

A Cathedral-specific alternative would admit a dedicated native reader
through Build. It would take only the borrowed image or resident and
return copied values. This adds a trusted implementation responsible for
read width, range, lifetime and the external access rules. Should Cathedral
admit that extra boundary or keep those checks in Omega?

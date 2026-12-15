# Cathedral in Omega

Follow a [desktop boot](../wiki/architecture/repository_layout.md#follow-a-desktop-boot)
or start with the owner of the decision you want to change.

| Owner | Question | Start here |
| --- | --- | --- |
| [Kernel](../wiki/architecture/kernel/index.md#kernel-entry-points) | Can the caller do this? | [UEFI entry](kernel/boot/uefi/main.omg) or [session enforcement](../wiki/architecture/kernel/core.md#kernel-core-session-coordinator) |
| [Platform](../wiki/architecture/platform/index.md#common-platform) | How do independent programs cooperate? | [Services](../wiki/architecture/platform/index.md#service-boundaries) and [process runtime](../wiki/architecture/platform/runtime.md#omega-process-runtime) |
| [Distribution](../wiki/architecture/distribution/index.md#desktop-composition) | Which programs run and what does each get? | [Composition](distribution/profile.json) and [Boot Matrix](../wiki/architecture/distribution/session.md#boot-matrix) |

[External UEFI declarations](../wiki/history/hardware/uefi-contracts/PORT.md) predate the three owners.
New OS protocols belong to the kernel or platform owner of the boundary.

The [navigation guide](../wiki/architecture/discoverability.md) explains provider
selection and IPC. For build commands and current verification see the
[work index](../TASKS.md).

## Language compatibility

Follow Omega's current [machine contract](https://github.com/CathedralOS/Omega/blob/main/wiki/spec/language/machines.md)
and [nested-machine guide](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_4_nested_machines_transitions.md)
when adding or changing source. Compiler acceptance alone is insufficient: the
compiler temporarily accepts forms that the language specification has retired.

Use nested `machine` declarations for local control flow, with explicit runtime
arguments and their own checked contracts. Private requirements may be inferred
when every incoming call establishes them; callers must retain justified facts,
result typing and recursive reasoning across the unified machine path. Missing
compiler support is not a reason to restate those contracts throughout Cathedral.
Nesting captures no runtime data. Keep loops as terminal transitions so the
compiler must preserve their constant-stack behavior. Names such as `State` or a
`state.omg` data module are ordinary names and need no cosmetic renaming.

The existing tree still contains migration debt: `state` declarations, older
`pub` declarations, data-owned machine namespaces and standalone boundary
requirements. Most of the old library source is outside the normal desktop's
compiled closure. Review each form against its owning upstream contract; do not
bulk-rewrite provider identities or weaken resource contracts to obtain a build.
Qualify a changed package through its actual consumers. Record the exact compiler
and runnable evidence in [the handoff](../TASKS_RUST.md), and qualify the full F5
composition before replacing its pinned compiler. A successful app migration does
not establish compatibility of the separate native kernel or every library port.

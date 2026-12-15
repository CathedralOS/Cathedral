# Cathedral documentation

Start with the [specification](spec/README.md) for accepted behavior.
To trace the implementation, choose the owner of the decision.

| Owner | Start here |
| --- | --- |
| [Kernel](architecture/kernel/index.md) | [Boot](architecture/kernel/boot.md), [syscalls](architecture/kernel/runtime.md), [task admission](architecture/kernel/core.md) |
| [Platform](architecture/platform/index.md) | [Protocols](architecture/platform/protocols.md), [storage](architecture/platform/storage.md), [input and display](architecture/platform/io.md) |
| [Distribution](architecture/distribution/index.md) | [User session](architecture/distribution/session.md), [workspace](architecture/distribution/workspace.md), [applications](architecture/distribution/index.md#desktop-composition) |

[Follow a desktop boot](architecture/repository_layout.md#follow-a-desktop-boot)
across the owners or [trace a provider](architecture/discoverability.md#crossing-a-build-boundary)
through its build plan.

## What each section owns

| Location | Read it for | Authority |
| --- | --- | --- |
| [spec/](spec/README.md) | Accepted Cathedral contracts by subject | Normative for covered behavior |
| [design/](design/design.md) | Goals, rationale, alternatives, open design space | Informative; never fills spec gaps |
| [architecture/](architecture/repository_layout.md) | Repo layout and trust boundary inventory | Owns layout and TCB inventory, not platform behavior |
| [tools/](tools/index.md) | [Source map](../tools/README.md), build commands and test selection | Developer guide |
| [boot/](boot/boot_sequence.md) | End-to-end boot walkthroughs | Informative |
| [proposals/](proposals/README.md) | Concrete candidate contract changes | Non-normative until accepted into spec |
| [drafts/](drafts/README.md) | Temporary investigations and migration notes | Non-normative |
| [Hardware](history/hardware/index.md), [kernel](history/kernel/), [Matrix](history/matrix/) and [lab records](history/distribution/labs/) | Source provenance, retired fixtures and earlier verification runs | Historical evidence |
| [decisions/](decisions/0001-repository-layout.md) | Durable architectural decisions and rationale | Records why; resulting contract belongs to its owner |
| [speculation/](speculation/future_browser.md) | Long-range explorations | Not committed design |

## Sources of truth

The specification defines accepted behavior and may run ahead of code, so each page tracks spec coverage and implementation coverage separately.

[Kernel ABI definitions](../source/kernel/contracts/) and [platform protocols](../source/platform/contracts/)
own encodings. The spec owns their meaning and invariants.

Code and implementation guides report what is built today. Design chapters explain direction but cannot add omitted spec rules. Proposals and owner questions change nothing until accepted into the spec and affected contracts.

## Missing contracts

The [specification index](spec/README.md) tracks coverage, including unwritten topics. Never add empty spec pages; create one only once at least one accepted rule exists, noting its coverage and remaining gaps.

Put open semantic or trust decisions in [`OWNER_QUESTIONS.md`](../OWNER_QUESTIONS.md)—not extraction, implementation, or deferred research.

The [rendering and composition proposal](proposals/0000_rendering_and_composition.md) covers retained drawing, Matrix nesting, backing, and CPU/GPU presentation (distinguishing Rust experiments from candidate rules). The [input and pointer proposal](proposals/0001_input_and_pointer_leases.md) covers source multiplexing, Matrix cursor leases, attribution, and pointer/seat/focus relationships.

## How these docs are written

Write so a reader who stops early gets the core point and one who keeps reading gets the detail.

- **Lead with the claim.** State what the thing is or does in the first sentence; put detail next in decreasing importance.
- **One idea per sentence.** Prefer periods over em-dashes, semicolons, or parentheticals; use an em-dash only for a real aside.
- **Bold a term once, where it is defined.** Never bold for emphasis; use italics sparingly.
- **State the design, not its history.** Describe how it works today. "Decided", "settled", "rejected", "now holds", and "previously" belong in commits and the [gap register](design/gap_register.md). Frame alternatives directly: "We do not X because Y."
- **Cut the filler adverbs.** Drop or replace empty words like honestly, explicitly, deliberately, genuinely, precisely, simply, first-class, and orthogonal.
- **End when the content ends.** Skip closing summaries ("So:", "The point is"); lead with the point instead.
- **Structure over walls.** Use tables for comparisons/status, diagrams for flows/nesting, lists for parallel items, prose for arguments.
- **Real words.** Use clear terms (capability, principal, quiescence, attenuation), not insider abbreviations.
- **Name the legacy contract before the replacement.** Cathedral's value is its delta over existing systems.
- **Omega sketches over prose, and only real Omega.** Check keywords and constructs against `../Omega/wiki`; syntax may evolve, but the requirement it expresses is the point.
- **Cross-link by slug.** Write `[[capability_model]]`, not `[[00_capability_model]]`, so links survive renumbering.

Match each directory's register: specs state rules without persuading, design chapters argue and explain, boot pages trace sequences, and index pages act as maps.

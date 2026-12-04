# Rendering, composition and resource custody

Rendering must respect the Matrix authority tree without forcing an offscreen
image and pixel copy at every parent. This proposal splits retained scene
descriptions, resource backing, rendering execution, and display presentation.

| Status | Scope |
| --- | --- |
| Partially incorporated | Accepted rules live in the spec; wire protocols remain proposed |
| Specification coverage | Partial [presentation contract](../spec/human_surface/rendering.md); drawing ops and cache policies remain proposed |
| Implementation evidence | Bounded Rust drawing, shared pages, and a two-client retained compositor lab; no production scene contract or GPU backend |

The accepted presentation contract already covers placement, rendering demand,
scoped fullscreen, and backend-independent forwarding. It overrides anything
conflicting here, without locking in drawing opcodes, cache residency rules, or
GPU internals. Optional drawing commands alongside images and prepared glyph
rasterization are accepted. The accepted
[resource contract](../spec/human_surface/rendering_resources.md) covers
local/remote backing, destination-host funding, per-submission miss reports,
and reclamation. Read those specs first; the rest of this proposal explains the
rationale and open options within them.

## Read by responsibility

This page covers the problem, ownership split, and tradeoffs. Follow the links
for each area:

| Question | Owner |
| --- | --- |
| What does an app submit, and how do Matrices nest? | [Scene submission](0000_rendering_and_composition/scene_submission.md) |
| Who stores, pays for, reads and releases images and text resources? | [Resource custody](0000_rendering_and_composition/resource_custody.md) |
| How do software, GPU execution and scanout differ? | [Execution and presentation](0000_rendering_and_composition/execution_and_presentation.md) |
| What exists, what conflicts, and what would establish the proposal? | [Evidence and acceptance](0000_rendering_and_composition/evidence_and_acceptance.md) |

## Problem and boundary

Graphics stacks separate drawing APIs, shared image buffers, and presentation.
A shared buffer crosses processes by reference, though compositing still reads
its pixels into an output target. Linux's
[DMA-BUF model](https://docs.kernel.org/driver-api/dma-buf.html) separates
buffer exporters, importers, and completion fences. Neither buffer sharing nor
small drawing commands guarantees cheap rendering by itself.

Cathedral adds nested hosts: any app can act as its children's compositor,
control their layout and input, and pass them upward. Making every host
rasterize its own subtree ties pixel bandwidth to Matrix depth, while giving
every host write access to the final framebuffer merges their trust domains. We
need a middle path.

## Proposed ownership

The platform owns shared drawing and presentation. Distributions and apps pick
appearance, layout, widgets, and behavior inside the platform's protected
interaction rules.

| Owner | Responsibility |
| --- | --- |
| App or nested Matrix | Local scene, child placement, resources, and delegated presentation rights |
| Platform scene service | Accepted scene revisions, authority checks, resource refs, and scheduling |
| Platform renderer | Validated drawing, derived caches, and final target writes |
| Display/GPU provider | Hardware access, image import, completion fences, and scanout |
| Kernel | Isolation, memory tracking, IPC, and scheduling; no glyph, path, or window logic |

These are roles, not a requirement to split into five processes. Running as a
system service does not grant access to every framebuffer; any process that can
touch output memory joins that display's trust boundary.

Each app decides what it wants drawn; the scene service owns the accepted scene
for its output. Tracking scene state does not grant the scene service ownership
of app allocations or raw access to app memory.

```mermaid
flowchart LR
    app[App scene] -->|authorized descriptions and handles| matrix[Nested Matrix scenes]
    matrix -->|placement, clips and references| scene[Platform accepted scene]
    backing[App-funded shared backing] -->|bounded read leases| render[Platform renderer]
    scene -->|resolved drawing work| render
    render --> target[Presentation target]
    image[Eligible completed image] -->|authorized direct presentation| display[Display provider]
    target --> display
```

Input routing and protected prompts are left out of this diagram and stay in
[[windowing_and_compositor]]. Flattening drawing work never bypasses a host's
delegation, observation, or interception rights.

The [input and pointer proposal](0001_input_and_pointer_leases.md) covers input
sources, pointer leases, and cursors. Cursor assets use this proposal's
resource rules; permission to draw a cursor never grants permission to inject
input.

## Alternatives and tradeoffs

| Route | Benefit | Cost or limitation |
| --- | --- | --- |
| Every app submits finished images | Works with any rendering stack | Usually needs final composition; rendering at every parent multiplies work |
| Every app submits bounded drawing descriptions | Platform controls target writes and merges work | Puts drawing ops, validation, and resource tracking in the platform |
| Both descriptions and completed images | Ordinary UI shares rendering while custom engines stay flexible | Needs one lifetime/presentation model plus image import |
| Native writers share arbitrary target spans | Avoids intermediate buffers for cooperating code | Hardware page tables cannot isolate sub-page spans |
| Proved or sandboxed direct writers | Could enforce finer write bounds | Needs a full admission, access, and kill model; absent in the Rust lab |

We propose supporting both drawing descriptions and finished images. Row
borrows stay an internal renderer option. Nothing here forces all apps onto one
UI toolkit, adopts full SVG, or promises zero copies.

## Contract ownership and acceptance

Accepted rules live in the partial [rendering contract](../spec/human_surface/rendering.md);
compositor and seat authority stay in `spec/human_surface/compositor_and_seat.md`.
Shared-resource and revocation rules also rely on the authority, IPC, and
component specs. This proposal defines no production wire format.

Open owner questions live in [OWNER_QUESTIONS.md](../../OWNER_QUESTIONS.md).
The accepted contracts keep row splitting internal, keep command and resource
backing charged to the original allocator, and keep derived caches inside the
renderer's bounded memory with no cross-frame residency promise. The
[evidence page](0000_rendering_and_composition/evidence_and_acceptance.md) lists
conflicts and separates lab experiments from acceptance bars.

When accepted, rules move into their specs, machine-readable contracts, and
design docs; anything unaccepted stays proposed. Once superseded or merged,
delete the proposal text (Git keeps history).

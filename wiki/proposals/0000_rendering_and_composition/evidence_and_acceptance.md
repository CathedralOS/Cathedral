# Rendering evidence, conflicts and acceptance

The Rust lab tests narrow mechanisms. It does not implement the proposed
retained scene, resource service, or GPU presentation stack.

Status: supporting evidence for [rendering and composition](../0000_rendering_and_composition.md).
This page tracks what is tested today and what acceptance requires; open owner
decisions live in the linked queue rather than being copied here.

## Existing evidence

| Mechanism | Evidence | What it does not establish |
| --- | --- | --- |
| Copied drawing requests and shared pixel input | [Rust display contract](https://github.com/CathedralOS/Cathedral/blob/103c46f0cfe572ea984cf2e5cd2110105c72985d/source-rs/platform/contracts/display/display.rs), [provider](https://github.com/CathedralOS/Cathedral/blob/b9c5cfbdb176423fcef251800edbf5165983da54/source-rs/platform/services/display/surface/surface.rs) | Production drawing ops, retained resources, or atomic frames |
| Private pages, sealing and accepted readers | [Page contract](https://github.com/CathedralOS/Cathedral/blob/103c46f0cfe572ea984cf2e5cd2110105c72985d/source-rs/kernel/contracts/memory.rs), [runtime wrappers](https://github.com/CathedralOS/Cathedral/blob/9e9e9d6186095b8b60955a374c18df8b8d9142bd/source-rs/platform/libraries/user-runtime/memory/memory.rs) | Multi-reader delegation, revocable live borrows, or GPU fences |
| Bounded retained scenes and connection-scoped drawing | [Two-client compositor experiment](../../architecture/distribution/labs/compositor.md#retained-compositor-experiment) | Cross-process Matrix delegation, protected output, general resource lifetimes, or tear-free display |
| Separate host/child processes with root-resolved clips and no ancestor pixel buffers | [Persistent session experiment](../../architecture/distribution/labs/compositor.md#persistent-input-and-hosting-experiment) | Arbitrary Matrix graphs/effects, cache residency, general delegation, or GPU output |
| Flattened leaves versus ancestor copies | [Rendering investigation](../../architecture/distribution/labs/rendering.md#rendering-lease-investigation) | Nested Matrix IPC, arbitrary effects, alpha blending, or GPU speed |
| Checked row spans and native stores | Same investigation's host tests and QEMU bounds probe | Sub-page native isolation or proof-carrying admission |
| Handle and peer lifetime failures | [Memory fixture](https://github.com/CathedralOS/Cathedral/blob/c2efc32b3627559b37af5e163261a99563280450/source-rs/distribution/lab/memory/main.rs) | Persistent principal accounting, cache eviction, or async resource loads |

The rendering investigation logs host byte counts, timing bounds, and guest
mapping/IPC counters. Its repeated opaque-quadrant test cannot justify general
desktop speed claims. Keep numbers and commands next to that fixture rather
than duplicating them here.

## Design conflicts

| Existing position | Conflict or unresolved seam | Decision owner |
| --- | --- | --- |
| Commands and completed images are both accepted | Validate prepared resources and bounded drawing without forcing apps to rasterize | [Accepted drawing boundary](../../spec/human_surface/rendering.md#drawing-commands-and-completed-images) |
| Recursive compositor receives frames and presents a result upward | Forward scenes/resources with delegation and host interception without mandatory parent buffers | [Scene submission](scene_submission.md#authority-through-the-host-chain); acceptance evidence below |
| Hardware-separated programs submit commands or their own images | Row splitting is internal renderer work, never cross-process sub-page write access | [Final target writers](../../spec/human_surface/rendering.md#final-target-writers) |
| Revocation wording allows redeemed operations to finish | Accepted mappings and queued GPU work can outlive a producer or stop request | [Endpoint and accepted-lease lifetime](../../spec/communication/ipc.md#established-connections-and-service-authority) |
| Resource costs are bounded; shared backing and derived caches need clear ownership | Shared pages must keep an owner after producer exit, and derived caches must stay bounded | [Bounded retention and work](../../spec/human_surface/rendering_resources.md#bounded-retention-and-work) |
| Heavy GPU service is optional and contained; trusted output remains available | Accelerating the common renderer changes display trust and recovery dependencies | [Execution and presentation](execution_and_presentation.md#presentation-and-protected-output); device-profile evidence below |

These links point to open questions, not exceptions to authority rules.
Replaceable chrome and protected recovery live in the accepted
[compositor and seat contract](../../spec/human_surface/compositor_and_seat.md);
[focus](../../spec/human_surface/focus_routes.md),
[presentation](../../spec/human_surface/rendering.md), and
[resource](../../spec/human_surface/rendering_resources.md) contracts own their
accepted boundaries. Drawing ops, caching, and GPU details stay proposed.

## Acceptance evidence

Each slice needs a clear spec and matching tests. We can accept a software
scene protocol before any GPU backend, without claiming GPU import, scanout, or
device-reset coverage.

| Slice | Required evidence before its guarantees are claimed |
| --- | --- |
| Scene publication | Atomic bad-batch rejection, stale revisions, bounded graph checks, and resource generations |
| Nested authority | Parent clip/transform math, blocked sibling refs, host interception, and protected-layer denial over real IPC |
| Resource custody | Immutable publication, producer/reader crashes, slow completion, stale providers, and release only after the last reader |
| Demand loading | Slow, broken, or hostile providers cannot stall other output; missing-resource handling is visible and tested |
| Accounting | Big granted workloads run; metadata floods, pinned-byte leaks, cache growth, and parent-budget bypasses stay capped |
| Text/images | Clear shaping/raster roles, varied scripts and sizes, corrupt assets, and decoded-size caps |
| Software rendering | Matching pixels across nesting, retained updates, clips, alpha, and group effects |
| GPU/presentation | Supported import formats, image reuse, actual copy/upload counts, scanout rules, protected output, and device-loss recovery |

Budgets and fallback behavior need owner sign-off before conformance tests mean
anything. Example limits here are not universal ceilings.

## Experiments that discriminate between choices

Good test cases: a mostly static editor, a scrolling document, an animated
image view, and a full-frame custom renderer. Vary Matrix depth without
changing pixels, and add a subtree opacity/effect case to show when an
intermediate buffer is actually needed.

Log metadata bytes, pixel copies, uploads, allocated and pinned bytes, cache
hits, derived memory, IPC messages, CPU/GPU time, and presentation latency —
including idle cost and missed deadlines. Compare cold assets vs. warm caches
and large grants vs. backpressure. Host CPU times are not GPU or scanout
benchmarks.

These are evaluation guides, not a second task board or a rule that every
experiment must run before shipping an initial slice.

## Documentation changes on acceptance

Move accepted rules into `spec/human_surface/rendering.md`, updating authority,
IPC, and compositor/seat specs to match. Put wire formats in machine-readable
contracts, and update the graphics and windowing docs (especially text
placement) in the same change. Spec status stays separate from implementation
status.

Delete resolved owner questions once their specs land, and remove superseded
proposal text. Keep benchmark data and code limits next to the code.

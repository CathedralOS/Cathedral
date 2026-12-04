# Rendering execution and presentation

Rendering draws pixels; presentation puts finished images on screen. The scene
contract keeps those two steps separate across software and GPU backends.

The accepted [presentation contract](../../spec/human_surface/rendering.md)
owns backend-independent forwarding, completion, and fullscreen rules. The
mechanisms below are candidate options under
[rendering and composition](../0000_rendering_and_composition.md). This page
covers backends and scanout; resource budgets and lifetimes live in
[resource custody](resource_custody.md).

## Cost by path

| Path | Pixel work and authority |
| --- | --- |
| Bounded drawing descriptions | Trusted renderer writes the target under checked clips; apps need no raster buffer |
| Finished image in compatible shared backing | Import skips IPC copying; compositing still samples or copies into a target when needed |
| Pixel bytes in copied IPC | Copies bulk pixel bytes across IPC before drawing |
| Image at every ancestor | Re-composites once per intermediate subtree buffer |
| Eligible direct scanout | Display hardware reads the finished image directly; no composition buffer needed |
| Hardware planes | Display hardware blends eligible images within its plane, format, and placement limits |

Zero IPC copies, zero intermediate images, and zero compositing are separate
things. Copying a game's finished image does not re-run its 3D rendering, but
still burns memory bandwidth; GPU compositing still runs shaders even without a
CPU readback.

## Software execution

The accepted [final-target writer boundary](../../spec/human_surface/rendering.md#final-target-writers)
keeps independent apps on drawing commands or their own images. Row splitting
below is internal renderer work, not an app API.

The trusted software renderer can draw resolved commands into a shared back
buffer, handing out checked row slices internally while keeping ownership of
the target. With a separate back buffer, a failed frame can be dropped without
corrupting what is on screen.

Any native code holding a writable page can touch bytes outside a sub-page row
span. Draw order cannot fix that: a hostile last writer can overwrite earlier
content, and later draws cannot undo an unauthorized read. A trusted fixup pass
needs the original source data and costs extra work.

Today's Rust framebuffer path copies straight into the firmware GOP buffer,
with no production swapchain or direct scanout. Its row lab tests offscreen
math, not safe leasing of live scanout memory.

### Whole-page leases versus pixel rectangles

The accepted [IPC mapping boundary](../../spec/communication/ipc.md#shared-regions-and-capacity)
allows disjoint whole-page mappings inside a larger buffer, so a compositor
could see the whole buffer while each writer maps only its own pages. That is
an optional research path — not an accepted ABI or a blocker for commands and
images, and it never justifies sub-page write leases to untrusted apps.

With 4 KiB pages, a page-aligned linear buffer of 1,024 4-byte pixels per row
with no padding puts one row per page: whole-row leases fit, but left/right
half-row leases do not. General rectangles share pages with unrelated pixels,
and guard pages cannot fix sub-page sharing. Padding or page-sized tiles solve
ownership, at the cost of layouts the renderer and display hardware must also
accept or convert.

Instead, page-isolated surfaces forward as authorized references with placement
and clips, without baking an image at every parent. That forwarding model is
accepted: some effects still need intermediate buffers, and shared backing
avoids transport copies without eliminating final compositing.

Spatial isolation and temporal ownership are separate. Double buffering alone
does not stop a hostile app from mutating a submitted frame; stable output
requires enforceable write lockouts across every writable mapping and device
user. Today's row lab does not implement page leases.

## GPU execution

Drawing commands can drive a GPU backend without handing raw GPU command
buffers to UI apps. The backend picks tessellation or compute passes, glyph
atlases, sampling, and clipping; public rights stay about resources and drawing
bounds, never physical addresses.

GPU textures often use tiled layouts rather than linear rows (see
[Vulkan's tiling definitions](https://docs.vulkan.org/refpages/latest/refpages/source/VkImageTiling.html)).
Importing an incompatible format or layout may require staging or conversion,
so a portable protocol reports supported fast paths instead of promising
zero-copy everywhere.

A trusted backend can enforce clips with scissors, stencils, or shaders, but a
[scissor command](https://docs.vulkan.org/refpages/latest/refpages/source/vkCmdSetScissor.html)
is not a sandbox for arbitrary GPU shaders: unrestricted GPU commands can
change scissor state or write other memory. Validating GPU commands and
isolating device memory are separate requirements from clipping ordinary UI.

Custom engines keep a finished-image path: they render through an admitted GPU
provider into their own buffers and submit a version under the same lifetime
rules. Using the GPU never gives a child the root framebuffer, and neither CPU
proofs nor process labels imply GPU safety.

## Scheduling and completion

Ready resources unlock rendering; finished rendering unlocks presentation;
finished presentation plus the last reader exiting unlocks buffer reuse.
Queueing work is not completion.

Hardware pipelines need both enforced write lockouts and synchronization.
DMA-BUF's [buffer/fence separation](https://docs.kernel.org/driver-api/dma-buf.html)
is a useful reference, not a chosen Cathedral ABI: promising to wait on a fence
does not stop a hostile producer that still has write access to the buffer.

The platform bounds in-flight work so no client starves others. Hard GPU
deadlines depend on hardware preemption, fault isolation, and reset behavior;
software cost estimates cannot guarantee them, and no GPU backend exists yet.

Resource waits happen before final rendering. A presentation policy may skip
late frames without dropping dependent scene updates or freeing in-use buffers.
Lock/hide and cancellation rules are tracked in
[evidence and acceptance](evidence_and_acceptance.md).

## Presentation and protected output

The display provider picks direct scanout, hardware planes, or compositing
based on hardware limits and the active scene.
[DRM/KMS](https://docs.kernel.org/gpu/drm-kms.html) shows how modes, formats,
planes, and shared framebuffers are validated; fullscreen alone does not qualify
for direct scanout.

Protected prompts, screen capture, multi-monitor output, effects, or color
conversion can force compositing. A low-latency grant never overrides protected
prompts. Direct scanout hands a finished image to the display provider without
giving the app direct control of the display hardware.

Software fallback is a design goal, not proof that CPU and GPU paths are
interchangeable. Display recovery, GPU resets, and trusted-prompt availability
belong to the device/trust profile in [[media_and_graphics]].

# Chapter 02: Media & Graphics

The accepted [presentation contract](../../spec/human_surface/rendering.md)
defines surface placement, render demand, scoped fullscreen, backend-independent
image forwarding and completion, optional bounded drawing, and prepared glyph
rasterization alongside completed images. Concrete GPU paths, drawing encodings,
and internal renderer cache policies below remain design work, not device
guarantees.

> The low-level pipeline beneath the window manager: display server, GPU, decode, and audio. Each is capability-gated and kept narrow, because graphics stacks are historically a major source of OS complexity and instability.

## The Legacy Model

The media stack is the least-contained part of a legacy OS. GPU access means mapping a massive, vendor-specific userspace driver with broad DMA reach straight into the app. Video decode and audio mixing run through sprawling frameworks (VA-API, V4L2, PulseAudio, PipeWire, DRM-KMS), each with its own ad hoc permission rules. Screen capture is often all-or-nothing, and DRM pulls in opaque, attestation-hungry blobs. The result is an enormous attack surface, weak isolation between apps sharing a GPU, and a stack so complex that clean-slate OS projects routinely stall trying to rebuild it.

## The Cathedral Model

Every media service sits behind a capability-gated device boundary with a narrow first target: enough to play video, draw UI, and mix audio on one class of hardware—not a universal graphics platform on day one. This pipeline sits below [[windowing_and_compositor]]; this chapter owns bytes and frames while that chapter owns windows and trust. GPU access, video decode, and screen capture are all held capabilities, never ambient. An app renders only because it holds a rendering capability, and captures the screen only with a rare, attributed capture capability.

The rule is to say no early. Pick one GPU path, one decode path, and one audio graph for the first target, gate each behind a capability, and route everything through [[driver_model]] so untrusted vendor code stays isolated instead of mapped into apps.

The [rendering and composition proposal](../../proposals/0000_rendering_and_composition.md)
explores how scenes, pixel resources, and execution split beneath window
management—including retained drawing commands, image backing, leases, budgets,
and the software-to-GPU handoff. Those remain candidate designs, not a platform
ABI.

## Why the GPU is the minimized concern

GPUs are the least standardized hardware in the machine, so they sit at the edge of the design rather than the center. The difficulty has two distinct causes, and the OS can solve only one.

First is vendor opacity. A discrete GPU's command format and instruction set are undocumented and change every generation. The driver is millions of lines of closed vendor code, including a runtime compiler that turns shaders (SPIR-V, PTX) into secret machine code and runs untrusted shaders on a separate processor. APIs are standardized (Vulkan, SPIR-V, Metal), not hardware, so what the OS must drive stays proprietary. That clashes with the small, capability-confined driver model and explains why an OS project cannot simply write a clean GPU driver from scratch.

Second is hardware behavior, open or closed. A GPU is a bus-master DMA engine that reaches all system memory unless an IOMMU confines it. Preemption is coarse, so a long kernel can hog the device between submissions. Context isolation between clients has repeatedly leaked video memory, and GPU virtualization—the synthetic-device path from [[driver_model]]—is the hardest nesting case and often vendor-locked.

Cathedral treats the heavy GPU as an opaque boundary provider behind the hardware-isolation wall on the application side of [[kernel_architecture]]'s two-walls model. The OS confines it with an IOMMU, capabilities limiting which clients it serves and which memory it touches, and a scheduling budget—without pretending to prove it. It gets the same quarantine as any large foreign C++ binary. That matches modern GPU drivers anyway: most of the stack lives in userspace (Mesa or vendor code), with a smaller kernel driver handling command submission, memory management, and modesetting, fitting [[driver_model]]'s user-mode preference.

The key split is between the display controller and the render engine. Scanning out the compositor's framebuffer and setting display modes is far simpler than running a 3D and compute engine, and needs only a relatively clean display-controller driver. A working composited desktop therefore needs only scanout plus CPU rendering, keeping the heavy GPU as an optional, confined accelerator reached through a budget by graphics, compute, and ML clients. That separates "the system boots and shows a trustworthy UI" from "the full GPU stack works". The compositor and trusted path must never depend on the messiest component in the machine.

Cathedral cannot prove a vendor shader compiler, make coarse hardware preemption fair, or open closed hardware. Getting a truly clean GPU stack is partly a hardware-selection decision (targeting a documented or open GPU), which sits outside this OS design.

## Text and fonts

On 2026-10-25 the owner accepted optional platform drawing alongside completed
images; see [drawing and image submission](../../spec/human_surface/rendering.md#drawing-commands-and-completed-images).
App libraries own shaping, layout, and glyph selection. Apps can either
rasterize their own images or submit prepared glyphs and shapes for the platform
renderer to draw, while custom engines keep the image path. File parsing and
resource preparation stay isolated from writing the final output, though
prepared inputs still require validation, work budgets, and clear backing
ownership. The kernel interprets neither fonts nor drawing commands.

Drawing glyphs does not publish source strings or grant accessibility or capture
rights. The annotation design below is separate.

The text stack can optionally produce separately authorized **text-run annotations**: wire records carrying the source string, visibility, and run and ordering IDs. Runs are retained—announced once, updated when text changes, and removed when gone. That avoids resending unchanged text every frame, though storage, geometry queries, and access checks are still not free.

Geometry is pulled, never pushed. When asked "Where is this run right now", the renderer answers from the transforms it already holds—the same layout data it used to draw, not guessed screen boxes. In general, each glyph cluster reports its own position and orientation, so curved or path-aligned text works as naturally as a flat label. Runs lying on one plane collapse to a compact optimization: the string plus one transform for its line box. Only text warped on the GPU after submission falls back to a coarse hull with an approximate flag, leaving the pixel tier to supply exact bounds if needed. For reading, the string and rough location are the main payload anyway.

The OS owns the annotation schema, not one blessed library. The default text crate emits annotations automatically during rendering so text cannot drift from pixels. Custom stacks—a game engine's font pipeline or text on a 3D surface—can emit the same schema if they want legibility; because the renderer already has the string and transform, emission is cheap and optional. Secure text entry emits nothing at all, keeping secrets out of the annotation stream instead of filtering them later. The compositor brokers annotations without interpreting them; permissions and higher tiers live in [[windowing_and_compositor]]. The exact record layout here is a sketch, not a spec—the commitments are opt-in emission, one shared schema, retained state, and on-demand geometry.

Fonts and locale data are content-addressed shared assets ([[filesystem_as_database]]), not a special subsystem. The system ships an open-licensed core UI font and broad Unicode baseline, with large scripts and emoji as on-demand content-addressed packs. System chrome pins its fonts by hash so the trusted path always renders. Apps declare their fonts by hash too, turning the system font set into a deduplication cache and coverage floor instead of an ambient dependency: fonts the system already has are shared for free, missing ones ship with the app, and rendering stays reproducible without reviving implicit host dependencies.

Installing a font adds it to the user's realm, discoverable by querying font-typed objects—never by writing into the immutable system realm. Changing the system set takes a versioned update or org policy ([[multi_user_and_org_control]]), not dropping files into a global folder. Keeping font parsing out of the final renderer narrows what the renderer must trust, though real containment still depends on process and memory isolation plus input validation—calling a parser pure never proves it cannot compromise its own host.

## Concerns & Design Space

- **Display server / compositor pipeline.** Frame composition, scanout, and the boundary to display hardware beneath window management.
- **GPU access.** Capability-gated command submission with isolation between principals sharing the device and no ambient DMA.
- **Display controller vs render engine.** Scanout and modesetting use a relatively clean driver while the 3D/compute GPU stays an opaque, optional, confined accelerator, so the trusted display path never depends on the vendor GPU stack.
- **Video decode.** A capability over a decode-session provider, never a mapped library with broad memory access.
- **Audio graph.** A routed graph of capability-held nodes where mixing and capture are granted separately.
- **DRM / content protection.** Quarantine any attestation blob behind a narrow boundary, and decide whether the first target supports it at all.
- **Screen capture.** A rare, attributed capability ([[capability_model]]) with a visible indicator, never silent.
- **Window isolation & input routing.** Owned by [[windowing_and_compositor]]; the pipeline must never leak one principal's frames or input to another.
- **Accessibility & color management.** First-class pipeline consumers; accessibility gets a privileged, audited read path.
- **Frame scheduling / GPU budget.** Frame deadlines and GPU time are scheduled resources ([[scheduler_and_resources]]).
- **Low-latency media & power-aware rendering.** Latency and energy are explicit budgets, and rendering backs off under power policy ([[power_management]]).
- **Zero value.** A zero decode or render session is an inert null object ([[omega_substrate]] ZII): submitted buffers succeed with no output, draining cleanly without faulting, mapping vendor blobs, or touching device memory.

## Key Questions

- What single narrow GPU, decode, and audio path defines the first target device, and what stays out of scope?
- How does [[driver_model]] isolate untrusted vendor GPU and decode drivers so a driver bug cannot compromise apps or the kernel?
- How does screen capture expose an unspoofable in-use indicator?
- How do frame deadlines and GPU budgets fit into the general scheduler instead of a separate real-time silo?

## Omega Leverage

- GPU, decode, capture, and audio are capabilities plus service reach, audited on the same axes as every other boundary ([capabilities & effects](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_19_capabilities_effects_boundaries.md)).
- The pipeline wraps firmware and vendor drivers as explicit boundary providers, keeping the audited edge visible.
- Decode and render sessions map cleanly to state machines ([machines](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_3_machines.md)): configured → running → flushing → drained.
- Frame and audio buffer descriptors cross boundaries using numbered wire schemas and codecs ([wire protocols](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_14_traits.md#wire-protocols)).
- Omega does not provide GPU memory isolation; Cathedral and hardware mechanisms (such as the IOMMU) enforce that boundary.

## Open Questions

- Can today's monolithic vendor GPU stacks support a clean capability boundary, or does the first target need a simpler or software path until drivers cooperate?
- Should Cathedral support hardware DRM in v1, given the trust it demands?
- Can we drive the display controller cleanly enough that the compositor and trusted path never depend on the heavy GPU stack, even without an accelerated driver?

## Related
- [[windowing_and_compositor]] — window management above this pipeline.
- [[driver_model]] — isolating the GPU/decode vendor driver.
- [[scheduler_and_resources]] — frame scheduling and GPU budget.
- [[power_management]] — power-aware rendering.
- [[capability_model]] — screen capture and GPU access as held capabilities.
- [[kernel_architecture]] — the hardware-isolation wall the GPU blob sits behind.
- [[audio]] — the audio pipeline, in its own chapter.
- [[filesystem_as_database]] — content-addressed fonts and locale data, and the no-special-folders model.

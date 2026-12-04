# Chapter 06: Audio

> Shared sample backing and one final output mixer; authority nesting does not require a processing hop at every ancestor.

## The Legacy Model

Legacy audio stacks sprawl because six concerns each grew their own layer. Linux stacks ALSA for raw hardware, PulseAudio or PipeWire for per-app mixing and routing, and JACK for low-latency pro audio. macOS CoreAudio and Windows WASAPI look more unified yet expose the same surface. Across all of them, the same problems recur: playback is ambient (any process that opens the device makes noise, and historically could open the mic too); routing across speakers, headphones, HDMI, Bluetooth, and USB is stateful and brittle; per-app volume and ducking are bolted on; low latency demands privileged real-time threads that fight the main scheduler; and the microphone—the most sensitive sensor on the machine—is too easily read without the user knowing.

## The Cathedral Model

The accepted [shared-buffer playback contract](../../spec/human_surface/audio.md)
covers caller-funded sample buffers, preserved ancestor controls, final mixing
by the platform audio service, and
[scoped exclusive playback](../../spec/human_surface/audio.md#scoped-exclusive-playback).
Alternative graph designs live in the
[audio hierarchy investigation](../../drafts/audio_graph_notes.md). The capture
and focus policies below remain design proposals, and no Rust audio driver or
graph yet establishes a latency guarantee.

Playback is a held capability over shared sample memory funded by the caller.
The platform audio service reads authorized streams, mixes them once at the end,
and submits output to an audio driver. Ancestor Matrices can forward buffer
grants and volume or mute policy without copying samples at every level; the
kernel enforces memory mappings, funding, and wakeups. Driver DMA buffers and
IOMMU confinement stay distinct from IPC transport—an IOMMU confines hardware
memory access rather than mixing audio. Capture is a separate boundary, never
granted by playback permission, and timing promises require measuring the whole
service-and-driver path instead of assuming a scheduler reservation is enough.

## Mechanisms under consideration

This model reuses Cathedral's IPC rings, capabilities, and compositor nesting. Audio adds four specific concerns: timing, exclusivity, capture fan-out, and focus.

Real-time scheduling and resource admission help threads run on time, but they do not prove data readiness, bounded DSP work, or low device latency. Any real latency promise must measure period, buffering, DSP cost, underruns, and driver behavior across the actual path. Passing shared buffers through policy-only ancestors avoids an extra buffering and scheduling hop at every level, though it neither makes mixing free nor proves a fixed round-trip time. Latency numbers from other audio stacks are not Cathedral guarantees.

Effects and resampling do real signal work. They may live in explicit DSP components or inside the audio service; exact graph placement is still open. Parents that only attenuate authority or attach volume and mute controls need no submix, whereas parents applying bus effects can insert one. The goal is to preserve signal semantics without flattening every effect or forcing policy-only ancestors to touch samples.

[Scoped exclusive playback](../../spec/human_surface/audio.md#scoped-exclusive-playback)
mirrors scoped fullscreen: an app asks its enclosing Matrix for exclusive
playback, and the host may grant it locally, forward it upward, or keep mixing
normally without exposing raw hardware or giving up ancestor controls or the
reserved OS channel. When no other stream is active at the final mixer, the
service can pass the stream straight through as an optimization and fall back to
mixing whenever an alarm or system alert plays. Raw hardware-device handoff
sits outside the playback service.

Capture fans out from a single device read, and the microphone is shared by default. The capture server reads the mic once and fans the stream to every listener holding a capture capability—mirroring compositor capture fan-out—so a call app and a transcriber both receive it. A denied listener gets silence, a blank capture indistinguishable from a quiet room ([[human_permission_ux]]). Exclusive capture requires an explicit gestural takeover.

The OS assigns audio focus from the foreground window, and the reserved channel is a held capability. Because audio focus tracks window focus, apps cannot grab it; ducking (a call lowering music) is mixer policy over focus and stream class. Only the OS and explicitly authorized components hold the capability for the **reserved OS channel** (alarms, accessibility, system sounds), keeping it both unsuppressible and unabusable—the audio twin of the trusted path. Spatial audio runs as a filter consuming a listener-model sensor capability (head and room context), deferred along with other sensor models. App-audio capture excludes the reserved channel and no-capture streams by default, and displays its own watched indicator distinct from the mic-live indicator within the shared observation chrome.

## Concerns & Design Space

- **Streams as shared rings.** Playback and capture run over capability-scoped shared-memory rings; holding the capability is permission to play or record ([[ipc_and_service_invocation]]).
- **The mixer as a broker.** The audio server reads active streams, applies gain and effects, and writes the device buffer—the temporal twin of the compositor.
- **Real-time latency.** Audio hardware drains buffers on hard deadlines where misses cause audible glitches. The mixer wakes on the device clock in a real-time scheduling class ([[scheduler_and_resources]], [[time_and_clocks]]); pro-audio round-trip latency is the stress test.
- **Microphone as sensitive input.** Capture is default-deny, attributed, revocable, and shows a trusted-path live indicator. A blank capture grant yields silence so coercive apps cannot tell denial from a quiet room ([[human_permission_ux]]).
- **App-audio capture is the observation family.** Capturing another app's output (screen sharing with audio, OBS) mirrors screen capture ([[windowing_and_compositor]]): a grant over a node in the mixing tree. Your own streams are free, another app's require a grant, and the reserved OS channel is never capturable. Streams can mark themselves absent or substituted in capture mixes—enforced at mix time, never in the consumer—with the same OS-drawn watched indicator.
- **Routing and devices.** "Default output" and "default input" live in each principal's resolution environment and rebind live per app, so hot-plug, Bluetooth, and USB devices appear and disappear as driver components while the server reroutes.
- **Policy.** The mixer applies per-stream volume, mute, ducking, and foreground-driven audio focus. Alarms, accessibility, and system sounds use the reserved OS channel so apps cannot mute them.
- **A/V sync.** Audio and video share one clock ([[time_and_clocks]]), aligning a given sample with a given frame in wall-clock time.
- **Recursive policy without mandatory submixing.** Parents can attach routing and controls while final mixing reads authorized buffers directly. Real effects can still insert a submix, but nesting alone requires no sample copies.
- **DSP graph.** Effects, resampling, and spatialization are ordinary components wired together by streams.
- **Zero value.** A zero stream is its ZII zero value ([[omega_substrate]]): a zero playback stream mixes as silence, and a zero capture stream reads silence—matching blank capture so apps handed a zeroed stream emit and record nothing without faulting the mixer.

## Key Questions

- What workload and device measurements justify a latency or deadline promise across scheduling, buffering, data readiness, and DSP cost?
- Where should effects and resampling run, and which stages must stay inside the mixer's real-time cycle?
- How does capture fan out to multiple listeners, and what does a denied listener receive?
- Who assigns audio focus, and how do system sounds stay unsuppressible without becoming abusable?
- What does an app-audio capture mix exclude by default, and how does its indicator relate to the mic-live indicator?

## Omega Leverage

- Streams are capabilities plus domains over shared-memory rings, audited through the same authority-flow report as every other resource ([capabilities chapter](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_19_capabilities_effects_boundaries.md)).
- The audio server is a boundary provider: the audited edge between proved Omega code and raw audio hardware.
- The mixer maps directly to a state machine ([machines](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_3_machines.md), [states](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_4_states_transitions.md)): idle, running, draining, woken on the device clock.
- The mixer interface is a trait ([traits](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_14_traits.md)) any component can implement, so sub-mixing reuses one interface resolved from the client's environment ([modules & imports](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_15_modules_imports_visibility.md)).
- Buffer formats (sample rate, channel layout, frame size) use numbered wire schemas and codecs ([wire protocols](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_14_traits.md#wire-protocols)) shared by client and server.
- Omega does not provide real-time latency guarantees; Cathedral builds them on top of the scheduler ([[scheduler_and_resources]]).

## Open Questions

- What latency and workload bounds can the implemented shared playback path actually hold, separating policy-only nesting, DSP depth, and hardware/firmware effects without assuming exclusive handoff solves timing?
- How should head and room context reach spatial-audio filter components as a sensor capability once sensor-model work resumes?

## Related
- [[media_and_graphics]] — the display and GPU half of media; audio is the symmetric temporal half.
- [[ipc_and_service_invocation]] — the shared-region primitive that carries audio streams.
- [[scheduler_and_resources]] — the real-time class and budgets the mixer depends on.
- [[time_and_clocks]] — the clock behind latency, buffering, and A/V sync.
- [[human_permission_ux]] — microphone consent, the live indicator, and synthetic (blank) capture.
- [[driver_model]] — sound devices as components.
- [[windowing_and_compositor]] — the compositor whose mixing and recursive-composition pattern audio mirrors.

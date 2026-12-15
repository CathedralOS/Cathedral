# Audio hierarchy and shared resources

Nesting Matrices does not require a new sample buffer or mix step at every
parent. These notes separate routing authority from sample transport and list
the open questions for an audio prototype.

Status: shared-buffer playback and policy-only forwarding are accepted in
[the playback contract](../spec/human_surface/audio.md). Retained samples,
DSP graphs, and capture details below remain exploratory; the permanent design
doc is [Audio](../design/part_6_human_surface/06_audio.md). None of this is
implemented yet.

## Resource analogy

The [rendering proposal](../proposals/0000_rendering_and_composition.md) splits
scene descriptions from pixel buffers. Audio follows the same pattern:

| Rendering object | Audio counterpart |
| --- | --- |
| Retained image resource | Retained sample asset, such as a decoded chime |
| Image instance and placement | Playback instance with start time, gain, and pan/channels |
| Updating image producer | Streaming producer with a bounded ring of sample blocks |
| Group transform or opacity | Group routing, gain, or mute policy |
| Intermediate rendered image | Submix buffer for a shared effect or recorder |

Resource identity, buffer ownership, read access, and memory billing stay
separate. A playback instance does not copy its sample asset. Streaming rotates
buffers through fill, publish, read, and reuse, and must block the producer
from overwriting a block while it is leased for reading — raw shared memory
cannot enforce that against native code.

## Authority tree and processing graph

An app publishes a stream through its parent's authority while the mixer reads
the backing buffer directly. Parents can apply routing, gain, and mute controls
without copying samples, and flattening keeps those controls, revocations, and
observation rules intact without granting blanket access to map every child's
audio.

Add a real DSP node only when the audio math requires one. Nested scalar gains
usually collapse into one gain, subject to automation and rounding, whereas a
bus compressor cannot be replaced by compressing each source separately. A
submix also saves CPU when many streams share one effect. The goal is avoiding
useless copies, not flattening every node.

Playback and recording need separate capabilities: routing audio to speakers
never grants permission to read samples or record the mix. Capture exclusions
must run before any authorized recorder sees samples, even when streams share a
processing graph.

## Existing precedents

- [PipeWire graph scheduling](https://docs.pipewire.org/page_scheduling.html)
  separates graph setup from real-time mixing, pre-allocating shared buffers
  and sync state. Synchronous nodes run in dependency order; async links add
  one graph cycle of latency.
- [XAudio2 voices](https://learn.microsoft.com/en-us/windows/win32/xaudio2/xaudio2-voices)
  separate sample sources, submixes, and device outputs, using submixes for
  shared effects and format conversion.
- [Web Audio buffer sources](https://www.w3.org/TR/webaudio-1.0/#AudioBufferSourceNode)
  decouple reusable sample buffers from playback nodes, matching retained
  samples plus independent playback instances.

These are useful references, not Cathedral's capability model, isolation
guarantees, or hardware latency target.

## Timing and evidence still needed

The retired Rust lab had [reusable shared backing](https://github.com/CathedralOS/Cathedral/blob/9e9e9d6186095b8b60955a374c18df8b8d9142bd/source-rs/platform/libraries/user-runtime/memory/shared/README.md)
and service connections — transport primitives, not an audio driver, streaming
protocol, graph scheduler, or real-time guarantee.

A prototype should separate copy cost, DSP cost, and buffering delay across
increasing Matrix depth (both policy-only parents and real effects), logging
device period, clock, buffer fill, underruns, and CPU time. Fewer copies alone
do not prove low latency or on-time audio.

Before promising glitch-free playback, define late-producer behavior, clock
drift, buffer reuse, graph-swap points, and crash cleanup. The output path
needs bounded work and ready data so one late app never stalls other streams;
silence or explicit concealment beats silently replaying stale audio.

Exclusive playback is settled in
[scoped exclusive playback](../spec/human_surface/audio.md#scoped-exclusive-playback):
like scoped fullscreen, it keeps Matrix opacity and the reserved OS channel,
and allows single-stream passthrough only as an internal optimization when no
other stream is active. The playback service never hands out raw device access,
and latency numbers on other OSes prove nothing about Cathedral.

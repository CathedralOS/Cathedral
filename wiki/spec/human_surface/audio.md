# Shared-buffer audio playback

| Field | Value |
| --- | --- |
| Contract status | Current |
| Specification coverage | Partial |
| Implementation coverage | None |
| Last reviewed | 2026-12-01 |

## Baseline and ownership

Playback uses caller-funded shared sample buffers admitted by a platform audio
service. Authorized buffers can map directly to the final mixer without copying
samples or building a submix at every Matrix ancestor. The service mixes
admitted streams into an output buffer and submits it to the audio driver. This
is the baseline, not an exclusive-device handoff.

```text
App A's sample ring ----+
App B's sample ring ----+--> final mixer --> output buffer --> audio driver/device
Authorized system ring-+

Ancestors supply routing, permissions and controls; they need not copy samples.
```

- **Kernel:** enforces mappings and authority, accounts for resources, schedules
  threads and delivers [notifications](../execution/notifications.md).
- **Platform audio service:** admits streams, mixes audio and drives output.
- **Audio drivers:** talk to hardware.

An IOMMU, where present, constrains device DMA; it does not mix or play audio.
An app's shared buffer need not map to hardware. Drivers may stage buffers and
convert formats; this contract promises neither universal zero-copy nor a
latency bound.

## Authority hierarchy is not a mandatory processing chain

Forwarding an authorized buffer does not grant unrestricted control. The final
mixer still enforces ancestor routing, attenuation, volume, mute and revocation;
direct mapping never bypasses them. Mapping a buffer grants neither playback nor
recording rights. Only principals authorized to process or observe a stream may
access its samples; a routing intermediary does not need to map them.

Policy-only ancestors must not add a sample buffer, copy or processing hop just
because the Matrix tree is deeper; the final mixer can apply their controls
directly. Real DSP, format conversion or deliberate submixing may add nodes and
intermediate buffers when signal semantics require them. Flattening must
preserve those semantics: processing a combined bus differs from processing each
source separately.

Authority covers only the admitted stream and its controls. An ordinary client
cannot mute, replace or impersonate independently authorized system streams.
This isolation does not guarantee audibility when hardware is muted, a device
fails or a deadline is missed. Exclusive playback requests follow the
scoped-exclusive rule below and never suppress the reserved OS channel.

## Buffer protocol, funding and lifetime

Audio uses the existing [shared-memory IPC boundary](../communication/ipc.md),
not a new kernel payload queue. The audio service admits the sample format,
mapped capacity and resource bounds. Treat producer/consumer positions and frame
lengths as untrusted input: peer-written headers cannot enlarge a mapping or
authorize out-of-bounds access. Notifications signal only that work may be
ready, not that samples are valid.

The protocol must define when frames are published, consumed and reusable, with
synchronization suited to the backing. A writable mapping never becomes
immutable just because its owner promises not to write; readers must tolerate
concurrent writes or enforce stable ownership/snapshots. Never treat samples as
unchecked control metadata, pointers or buffer lengths.

Callers fund stream backing and admitted work; service and output buffers also
need an identified funder. Forwarding mappings must not silently duplicate
payload storage, drop accounting or allow unlimited streams. Backing stays valid
and funded while any consumer or device can access it. Closure, revocation,
producer death and driver retirement must stop or retire accesses before reuse;
unmapping in one process never proves DMA has stopped.

Late or malformed producers cannot stall the final service indefinitely or force
it to read unchecked data. The stream protocol must define bounded
underrun/overrun, failure and cleanup behavior. This contract selects no
concealment algorithm, ring encoding, sample format set or period size.

## Timing and evidence

Shared transport removes per-ancestor copies, not mixing, resampling, effects or
driver buffering. Deadline guarantees require an admitted workload and
end-to-end evidence across the device-facing path; real-time scheduling alone
guarantees neither ready data nor bounded DSP work. No Cathedral round-trip
latency target or glitch-free guarantee is ratified here.

Validation must separate policy-only nesting from real processing depth and
independently measure copies, buffering, deadline misses and work. Tests must
cover hostile producer controls, a stalled source beside a healthy one, and
buffer custody through teardown. Generic IPC proofs are reusable mechanisms, not
audio implementation evidence.

## Scoped exclusive playback

On 2026-12-01 the owner settled exclusive playback on the same model as
[scoped fullscreen](rendering.md#scoped-fullscreen). An app may request
exclusive playback from its enclosing Matrix or audio host, but the request
never grants raw hardware control or reveals whether the app runs directly on a
physical output or inside a nested Matrix.

The enclosing owner may honor the request within its scope (muting or ducking
sibling streams), forward it upward, or keep mixing normally while presenting
the stream as admitted. Exclusive playback never defeats ancestor controls
(mute, volume, capture policy, revocation) or suppresses the reserved OS channel
(alarms, accessibility, system alerts). The owner may withdraw it at any time.

If an exclusive request reaches the final audio service and no other stream —
including the reserved OS channel — is active, the service may take a
single-stream passthrough path at the stream's native format and sample rate
with minimal buffering. As soon as another stream or reserved system sound
starts, the service falls back to normal mixing. Passthrough is an internal
backend optimization, not a caller guarantee. Delegating a raw hardware audio
device (such as a USB interface) is separate device-capability delegation
outside the audio playback service.

## Deferred scope and implementation

Outside this partial playback contract: capture/microphone consent, capture
fan-out, focus assignment, routing UX, retained sample assets and spatial audio.
Adopting shared buffers does not silently ratify related design documents.

The [audio outcome](../../../TASKS_RUST.md#shared-buffer-audio-playback) tracks
the service, driver and ordinary consumer path. The
[audio design](../../design/part_6_human_surface/06_audio.md) and
[graph investigation](../../drafts/audio_graph_notes.md) keep the rationale and
unselected alternatives. No runtime implementation exists yet.

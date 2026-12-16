# Example applications

[Distribution guide](../index.md) · [Specification](../../../spec/README.md)

## Supplied capture viewer

[Source](../../../../source/distribution/applications/capture-demo/)

The installed Split matrix's CAPTURE control admits this standalone Omega process.
[process/main.omg](../../../../source/distribution/applications/capture-demo/process/main.omg) declares the process entry and probe modes,
then [process/preview.omg](../../../../source/distribution/applications/capture-demo/process/preview.omg) acquires its supplied broker,
interaction, and capture endpoints, requests one masked image, waits for
completion, and presents the sealed result in its granted local rectangle.

[native/process.json](../../../../source/distribution/applications/capture-demo/native/process.json) declares interaction and capture
imports with two channels and zero descendants. Disposable verification,
recipient-exit, and timeout probes live under `probes/{verify,recipient-exit,timeout}/`.

## Supplied input participant

[Source](../../../../source/distribution/applications/input-demo/)

A standalone Omega input participant whose owner chooses its entire world.
[process/main.omg](../../../../source/distribution/applications/input-demo/process/main.omg) establishes the supplied service broker
and copied owner-control endpoints, then [process/participant.omg](../../../../source/distribution/applications/input-demo/process/participant.omg)
acquires the offered input-producer connection, confirms it cannot broker storage,
registers its pointer and key channel descriptions, selects the right-hand
document, and drives synthetic input independently of physical focus.

[native/process.json](../../../../source/distribution/applications/input-demo/native/process.json) declares interaction and input-producer
imports with two channels and zero descendants. Disposable fault and cursor
variants live under `probes/{cursor,hold,disconnect,pressure}/` and select
the corresponding `Program` provider from `process/`.

## Omega UI demo application

[Source](../../../../source/distribution/applications/omega-ui/)

A standalone pure-Omega desktop application built directly over the
[Omega UI native library](../../../../source/distribution/libraries/omega-ui/platform/native/main.omg).
[process/main.omg](../../../../source/distribution/applications/omega-ui/process/main.omg) selects ordinary (`native/`) or traced
([native-trace/](../../../../source/distribution/applications/omega-ui/native-trace/)) execution.
[process/session.omg](../../../../source/distribution/applications/omega-ui/process/session.omg) establishes shared owner control and
interaction, polls scoped pointer/key input, drives animations, and publishes
atomic region surfaces through [process/presentation.omg](../../../../source/distribution/applications/omega-ui/process/presentation.omg).
[process/view.omg](../../../../source/distribution/applications/omega-ui/process/view.omg) owns the demo's controls (Theme, Reset,
Clear, Volume switch/slider, Workspace text field, and Close button).

The standard [presentation record](../../../../source/distribution/applications/omega-ui/native/presentation.json) supplies the
title **Controls** and a two-slider icon. [Build the CXE](../../../tools/packaging/programs.md#build-a-cathedral-executable)
with package `distribution/applications/omega-ui/native`. Install it on
Windows, then select the icon or ask to `open controls`. Use at least
360 × 336 logical pixels for the demo. The [CINE check](../../../tools/hosted/x64.md#independent-omega-ui)
exercises the same program with Interaction alone.

## Tone

[Source](../../../../source/distribution/applications/tone/)

Open **Tone** from the stock chooser to play a quiet 375 Hz reference tone.
Use the arrow on the last chooser tile to see more apps. The Right key also
advances from the last tile. Select the music note to start playback.
Press the keyboard’s audio mute key to mute the focused desktop subtree.
Press it again to resume at the previous volume. Click the square stop
button to close Tone. To close it with Enter, first click the Tone window
background to move keyboard focus from the chooser. Reopening Tone starts a
new stream.

With Tone focused, press **E** to ask for exclusive playback. The stop square
turns orange while the service reports an outstanding request. Press **E**
again to release it. The square returns to cream on release or owner
withdrawal. The stock host keeps mixing and the mute key still applies.

The process acquires stock Matrix interaction through its installed broker,
fills a five-page shared ring with stereo S16LE samples, and grants a read view
to the audio service through its parent. The aligned sample pattern repeats at
the ring boundary. The producer replenishes its published position only as the
mixer reports consuming frames. Close releases the stream and the writer.

The [distribution profile](../../../../source/distribution/profile.json) installs Tone in the ordinary
realm and nested user template. The [platform audio protocol](../../../../source/platform/contracts/audio/protocol.omg)
defines the stream operations.

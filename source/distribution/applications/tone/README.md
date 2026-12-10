# Tone

Open **Tone** from the stock chooser to play a quiet 375 Hz reference tone.
Use the arrow on the last chooser tile to see more apps. The Right key also
advances from the last tile. Select the music note to start playback.
Press the keyboard’s audio mute key to mute the focused desktop subtree.
Press it again to resume at the previous volume. Click the square stop
button to close Tone. To close it with Enter, first click the Tone window
background to move keyboard focus from the chooser. Reopening Tone starts a
new stream.

The process acquires stock Matrix interaction through its installed broker,
fills a five-page shared ring with stereo S16LE samples, and grants a read view
to the audio service through its parent. The aligned sample pattern repeats at
the ring boundary. The producer replenishes its published position only as the
mixer reports consuming frames. Close releases the stream and the writer.

The [distribution profile](../../profile.json) installs Tone in the ordinary
realm and nested user template. The [platform audio protocol](../../../platform/contracts/audio/protocol.omg)
defines the stream operations.

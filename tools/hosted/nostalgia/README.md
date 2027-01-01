# Nostalgia on the Cathedral audio contract

This optional Linux x86-64 check links the actual NES console facade and
[Cathedral's period adapter](../../../source/platform/contracts/audio/period.omg).
The boot profile has no dependency on either sibling project.

Place these checkouts side by side. The verified revisions were
[CathedralOS/Nostalgia at 089f987](https://github.com/CathedralOS/Nostalgia/tree/089f9879171b41a6716a798ea3e2c201653e9155)
and [CathedralOS/Silicon at b6e3ead](https://github.com/CathedralOS/Silicon/tree/b6e3eada50825f99018b6ab956cfe0deeecf7fb0).
Use Omega and its matching library at `759616677ecea7dd245f66ebfa406ae6cf7ba023`.
Run from Cathedral.

```sh
omega build --tests --psi-work-budget 200000000 source/platform/contracts/audio/build.omg
omega build --build-dir build/host/nostalgia tools/hosted/nostalgia/build.omg
build/host/nostalgia/cathedral_nostalgia_check
```

The native check exits zero on success. It constructs a diagnostic cartridge
in memory, checks video buffer dimensions and 48 kHz audio, saves a snapshot,
restores it and repeats the same input. The state hashes must agree. It then
varies controller input over 600 more frames and checks the residual sample
count after every frame. The adapter retains a full 1,024-frame stereo period
until the caller clears it. Only the reported number of input bytes have been
consumed. The unit tests cover a split word, signed extrema, malformed input,
a blocked producer and retrying the suffix.

This exercises conversion and in-memory replay on the host. No pixels are
displayed, no audio stream is opened and no disk state is written. The NES
board's inline 2 MiB ROM alone exceeds the 256-page stack in the
[guest image contract](../../../wiki/spec/execution/executables.md).
A guest integration needs separately funded backing for large application
state, with lifetimes independent of transient display and audio loans.

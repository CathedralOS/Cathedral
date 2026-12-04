# Supplied capture viewer

The installed Split matrix's CAPTURE control admits this standalone Omega process.
[process/main.omg](process/main.omg) declares the process entry and probe modes,
then [process/preview.omg](process/preview.omg) acquires its supplied broker,
interaction, and capture endpoints, requests one masked image, waits for
completion, and presents the sealed result in its granted local rectangle.

[native/process.json](native/process.json) declares interaction and capture
imports with two channels and zero descendants. Disposable verification,
recipient-exit, and timeout probes live under `probes/{verify,recipient-exit,timeout}/`.

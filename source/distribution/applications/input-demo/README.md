# Supplied input participant

A standalone Omega input participant whose owner chooses its entire world.
[process/main.omg](process/main.omg) establishes the supplied service broker
and copied owner-control endpoints, then [process/participant.omg](process/participant.omg)
acquires the offered input-producer connection, confirms it cannot broker storage,
registers its pointer and key channel descriptions, selects the right-hand
document, and drives synthetic input independently of physical focus.

[native/process.json](native/process.json) declares interaction and input-producer
imports with two channels and zero descendants. Disposable fault and cursor
variants live under `probes/{cursor,hold,disconnect,pressure}/` and select
the corresponding `Program` provider from `process/`.

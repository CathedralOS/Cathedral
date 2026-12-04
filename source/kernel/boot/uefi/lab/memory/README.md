# Post-handoff memory lab

[main.omg](main.omg) defines `Kernel::start(image, initial_storage)`. It creates a zero-initialized local `KernelState` and lends it to `Kernel::enter`, which checks the context and copied handoff, splits and rejoins storage, tests resident memory, builds a page and page tables, captures firmware paging, and runs and retires a temporary mapping. Any failure retains all owned roots and children in its idle state.

Modules: [lifecycle.omg](lifecycle.omg) runs split/resident tests, [page.omg](page.omg) handles aligned page ownership, and [mapping/mapping.omg](mapping/mapping.omg) coordinates the temporary mapping—delegating firmware-table walks to [firmware/firmware.omg](mapping/firmware/firmware.omg), hardware table ownership to [custody.omg](mapping/custody.omg), CR3 switching and retirement to [activation.omg](mapping/activation.omg), and destination checks to [region.omg](mapping/region.omg).

[diagnostics/markers.omg](diagnostics/markers.omg) writes fixed COM1 marker strings while the coordinator handles polling, timeouts, and stage success. Splitting the remaining coordinator into stage continuations and removing repeated UART waits stays pending until after compiler qualification. This lab is neither normal Rust process startup nor an Omega scheduler.

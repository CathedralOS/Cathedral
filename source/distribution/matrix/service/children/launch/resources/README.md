# Stock matrix resource offers

For live task state and IPC follow the [Matrix process](../../../../process/README.md).
The Rust integration and tests described below are historical port records.

Start at [main.omg](main.omg) to fit a program's declaration to its owner's offer. Policy functions take named capacities, optional declarations, and admission outcomes—never raw native packets. Ordinary F5 matrices (including nested copies) run this policy as distribution defaults, not a platform-wide rule or authority to exceed kernel caps.

[recipes.omg](recipes.omg) defines stock offers for the launcher, picker, background, workspace apps, and selected user. Configuration sets launcher/app page caps and app surfaces. The picker gets host-sized backing and reserves six surfaces for itself before offering the rest to the chosen user. The background gets interaction only, with no storage offer. CPU zero keeps the inherited ceiling.

[funding.omg](funding.omg) computes stock funding: what admitting a child costs the funder (child limits and slots plus owner-control, interaction, storage, and producer links), the shortfall to request from the parent (keeping 512 reader pages whenever lending any, enough for a max-size object), and the growth ceiling for a child with descendant capacity—up to 7680 private pages, 15360 reader pages, 1664 channels, 192 slots, and 51200 frames, or its initial grant if larger. Because grants count cumulative funding, the ceiling caps a session of nested launches while kernel per-account caps bound active holdings. The standalone Omega matrix calls this directly; the Rust host still runs its own copy.

[main.omg](main.omg) bounds realm program requests:

- An explicit profile must fit private pages, reader pages, channels, and descendants; excess is refused rather than silently shrunk. Surface requests stay separate.
- Unprofiled desktop apps receive bounded defaults (more pages if declaring descendants), always capped by the owner's offer. Other roles keep offered pages, and omitted resource fields keep offered channels and descendants.
- [Surface admission](surfaces.omg) rejects requests above the cap. A descendant host prefers spare surfaces left after chrome and background (unprofiled hosts cap that preference at 16); leaves request only their minimum. A preference below minimum yields an empty range rather than exceeding backing.

The Rust [resource adapter](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/policy/resources.rs) calls Omega through the [private native codec](../../../../bridge/policy/resources.omg), which alone owns operation codes, packet offsets, and error numbers. [Realm setup](../../startup/realm/README.md) applies role offers, and [children/admission.rs](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/service/children/admission.rs) feeds decoded profile facts while still handling one-shot funding, transport overhead, arithmetic checks, preferred-to-minimum surface allocation, kernel reservations, and rollback. Failed Omega decisions return before any kernel step; images, slots, reservations, and capabilities stay in Rust.

Legacy catalogue launches and image/transport funding remain in Rust. This packet is temporary plumbing, not an app manifest or IPC contract.

[Service matching](../imports.omg), [live-layout planning](../../configuration/main.omg), bounded image scanning, and declaration decoding also run in Omega; byte mapping and layout publication remain in Rust.

[Compiled tests](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/tests/resources.rs) verify role limits, picker capacity, strict profile refusals, defaults, owner ceilings, and surface bounds. See `TASKS_RUST.md` for full host and guest test status.

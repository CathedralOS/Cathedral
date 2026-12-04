# Derived rendering resources and residency policy

The accepted [resource contract](../../spec/human_surface/rendering_resources.md)
covers image identity, local sharing, remote uploads, retirement, and safe
reclamation. The [presentation contract](../../spec/human_surface/rendering.md)
covers demand and backend boundaries. This page holds remaining internal cache
and loading notes; it does not override those specs.

## Demand acquisition alternatives

Registering a resource does not mean decoding or pinning every byte right away.
A renderer can load a needed version, tile, or resolution asynchronously from
its provider — via a read lease locally, or an upload remotely. Exact loading
and caching guarantees are not settled yet.

Under the accepted [missing-resource rule](../../spec/human_surface/rendering_resources.md#unavailable-resources-and-submission-results),
the renderer skips missing draws, keeps rendering everything else, and reports
misses on that submission so slow providers cannot stall the screen. Hosts may
pass explicit fallback content, but the renderer never substitutes anything
silently. In-flight loads keep backing alive until finished. A quiet remote
provider is not confirmed dead, and existing local copies keep their own
lifetime.

## Representations and text

Importing compatible memory skips an IPC copy, but does not mean the renderer
will never allocate derived data: compressed images still need decoding, GPUs
may need tiled copies, and text uses a glyph atlas. Those allocations count as
derived resources.

Static images reuse one registered version; animated images publish new
versions and can cycle through a bounded pool whose slots unlock for writing
only after release. Image decoders do not have to run inside the final
renderer.

Font bytes, shaped glyph runs, and rasterized bitmaps have separate lifetimes.
A glyph cache key must include the font version plus every rendering parameter
that changes pixels — font ID alone is not enough. Positioned runs can stay
cached even if their atlas glyphs are evicted; moving glyphs in the atlas is
private to the renderer, never exposed as raw pointers.

A shared platform font cache runs under a platform budget. Private font and
image caches require explicit sharing and a billing rule. We do not assume
derived copies fit in the producer's buffer, or that deduplicated data is free
to keep forever.

## Bounded demand without tiny universal limits

Separate budgets track each kind of load:

| Budget | What remains charged |
| --- | --- |
| Backing storage | Physical pages until actually freed |
| Metadata | Registered resources, versions, scene nodes, and queued batches |
| Active imports/pins | Pages kept alive by a consumer or device lease |
| Derived caches | Decoded images, glyph atlases, GPU copies, and intermediate buffers |
| Work and submissions | Decode, upload, and render work plus in-flight async jobs |

Physical backing is billed once to its owning account. Importers also spend a
separate pin-allowance quota to cap how much memory they can keep alive — not a
second physical copy. Forwarding through Matrices never erases who pays for the
backing or who pinned it, and an exited process cannot zero out the bill for
pages still in use.

We propose negotiated budgets conserved across parent and child: a game or
editor gets a larger budget than a status indicator. Running out causes
backpressure or explicit rejection instead of unbounded queues, and every batch
is checked whole before acceptance.

Evicting unused caches and dropping inactive imports frees pressure, but active
readers or GPU jobs are never killed just to satisfy a counter. Under the
[bounded retention rule](../../spec/human_surface/rendering_resources.md#bounded-retention-and-work),
shared backing stays billed to its allocator until released, and derived caches
stay inside the renderer's own bounded memory with no cross-frame residency
guarantee.

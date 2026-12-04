# Owned matrix surfaces

Start at [surface.rs](surface.rs): it conserves rank ranges, checks local names, clips
retained primitives, and retires revoked objects. The stock
[request coordinator](../../../../../distribution/matrix/service/requests/surfaces.rs)
verifies the connection, reserves upstream backing, and returns a fresh local handle. Its
[root adapter](../../../../../distribution/matrix/service/parent/rendering.rs) maps its
ranks into the compositor's bounded
[tile array](../../../../services/display/composition/scene/tiles.rs). Children never see
ancestor pixel buffers or process IDs.

## Capacity and ownership

The compositor has 64 primitive slots. Owner-only `SURFACE_LIMIT` divides that budget
among direct children without exceeding the parent's allowance; nested matrices learn
their budget via `POLL` and apply the same rule, never minting extra slots. Changing a
child's budget fails while it holds live objects; revocation retires them and returns the
budget, requiring an explicit regrant after replacement.

`SURFACE_CREATE(epoch, rank)` requests one local stacking rank within that budget. The
provider validates the rank and allocates an upstream object before issuing a fresh local
handle; failed upstream allocation creates nothing. Ranks specify stacking order, not
permissions or global tile indices. `SURFACE_INFO` reports only the caller's budget and
live count. Identical handle numbers in different children can name unrelated objects.

`PAINT(epoch, handle, x, y, width, height, rgb)` updates a surface's retained rectangle.
Each matrix validates binding and handle, clips to its viewport, and translates one hop.
Apps supply local content; matrices control placement, clip, and stacking range, so
repainting never raises a surface above another subtree. `surface_range` lets an owner
pick a disjoint range; `surface_limit` grabs free space. Neither shifts live sibling
ranks. The stock matrix puts child 0 ranks at the bottom and child 1 ranks on top
regardless of launch order so inner subtrees stay below outer siblings, keeping the same
range across replacements.

`ERASE(epoch, handle)` frees both the local surface and its upstream backing. Hidden or
zero-sized rectangles stay allocated until erased. Handles never repeat in a child slot,
even across reconnects, so old handles cannot hit a reused rank. Upstream handles and
rank offsets are never exposed to children.

## Rendering demand

Visibility, input routing, and frame demand are separate. `World::visible` updates
clipping and demand, and the owner replays retained surfaces. `POLL` word 4 bit 55
(`NO_FRAMES`) tells the app no frames are currently needed (`poll_frames` decodes it
cleanly alongside key masks and upper budget bits); wakes only hint to re-poll, leaving
views, grants, and dimensions intact.

`World::inherit_poll` propagates demand down nested matrices while respecting locally
hidden children. Hiding keeps existing keyboard focus and active pointer capture while
blocking fresh pointer hits; owners call `deactivate_input` separately to drop those
routes (used by stock taskbar switching). Notes and Colors pause drawing while keeping
input and storage active, then repaint dirty state once demand returns. Owners can also
request a single frame via `request_frame`: POLL bit 54 (`FRAME_REQUESTED`) prompts the
app to read FRAME_DEMAND, finish drawing, and reply FRAME_READY with the ticket. Demand
lasts until owner release, stale cleanups cannot cancel a newer ticket, and view or
surface-budget changes invalidate pending requests. Notes supports this handshake, though
default matrices do not trigger capture yet; see
[capture provider obligations](../../capture/README.md). This hint does not enforce CPU
limits on an app.

## Placement and lifetime

Same-size moves replay retained geometry without asking apps to repaint. Changing
viewport size or key grants invalidates surfaces so apps read the new epoch and recreate
them. Revocation, disconnect, and subtree cancellation retire surfaces and flush upstream
erasures before the next wait (a parent that already revoked an object may reject cleanup,
while other transport errors fail). Retained state lives in process-private static memory
and replays or retires one surface at a time, avoiding heap allocation and keeping debug
stacks within bounds.

## Retained bitmaps

`SURFACE_IMAGE(epoch, handle, x, y, width, height, stride)` attaches one sealed memory
object. [Image requests](../../../../../distribution/matrix/service/requests/images.rs)
validate authority and pixel bounds, preview clipping, forward upstream, and commit only
on success. Pixels are little-endian RGBX u32 (top byte ignored); positive clipping
keeps the original stride. Each matrix keeps an unmapped read right for replay in
[its parent adapter](../../../../../distribution/matrix/service/parent/images.rs), and
only [the root compositor](../../../../services/display/compositor/matrix.rs) maps pixels.

Every hop shares the [same backing object](../../../../../kernel/core/user_tasks/memory/README.md)
with no intermediate pixel copies, though final software composition still reads pixels
to write scanout. Replacing or erasing a surface drops the old read right; subtree stop
flushes ancestor erasures before returning child funding. Validation failure keeps the
previous image, while transport loss remains an ambiguous commit.

Distribution policy sets private and reader quotas via owner-only `RUN_PAGES` before
spawn—no executable kind gets implicit memory. Because the kernel reserves a reader slot
and pages before queueing each attachment, both retained images and in-flight
replacements need headroom. The desktop uses one-page images with replacement headroom;
eviction, streaming, and live quota edits are not implemented.

## Bounded cursor presentation

`SURFACE_CURSOR(epoch, handle, x, y, width, height, rgb)` draws a built-in 7x12 arrow on
an owned surface, clipped by width and height (not scaled), with empty pixels showing
underlying content. Each matrix clips, validates handles, and translates just like a
rectangle, and the root keeps a small primitive without a bitmap or full-screen cursor
buffer. Moving damages old and new bounds; unchanged content skips repaint.

This is only a visual primitive—not an input grant, participant badge, focus selector, or
stacking bypass. Owners must fund and place cursor surfaces, which draw from the same
surface budget, hide with their subtree, retire on disconnect or revocation, and replay
on same-size moves. Staged presentation can update cursors atomically; the compact
rectangle packet cannot.

Host tests verify clipping, stale/oversized refusals, transparency, occlusion, damage,
and teardown. Desktop probes check real pixels across two hops, staging/commit, retained
moves, and edge clips. [Split](../../../../../../source/distribution/applications/split/README.md)
uses an owner-funded cursor surface for AUTO alongside the physical cursor. Per-pointer
suppression and attribution remain open work.

## Evidence and limits

[Host tests](tests.rs) verify conservation, exhaustion, independent handle sequences,
stale handles, clipping, retained moves, teardown, and three-level stacking ranges.
[Colors](../../../../../distribution/applications/colors/session/surfaces.rs) fills its
budget, checks exhaustion, releases and reuses surfaces, and tests stale handles.
[Desktop probes](../../../../../distribution/desktop/lab/probes.rs) check real pixels
after surface removal, restoration, subtree moves, and overlap with an outside sibling,
including under CPU pressure and repeated subtree replacement.

This is a bounded rectangle/image/cursor lab, not a full compositor API. Stock matrix has
five child slots (chrome, three apps, background), while `World<N>` sets capacity freely.
The lab has 64 root primitives and 31 process accounts; rich text, streaming images, and
live quota edits remain future work. Explicit root-tree recovery after provider loss and
bounded atomic commits (BEGIN/stage/COMMIT and compact rects) are implemented. Old fixed
six-path keys and two-level encodings are gone; recursion is bounded only by budgets and
the process arena.

## Publication scheduling

[Request validation](../../../../../distribution/matrix/service/requests/presentation.rs)
checks every update before
[the parent publisher](../../../../../distribution/matrix/service/parent/presentation.rs)
begins. The service resumes publishing after each reply while answering other children's
local queries and holding dependent events in
[bounded stream slots](../../../../../distribution/matrix/service/deferred.rs).
Placement, revocation, and disconnects wait until publication ends so geometry stays
stable mid-commit. Transport loss retires the matrix; this is not a durable
cross-provider transaction.

`PRESENT_RECTS` packs one or two existing rectangle updates into a single 64-byte packet
with full-width local handles, checked u16 coordinates, and 24-bit RGB. Each hop clips
and remaps normally, checking the whole packet before staging so a bad second rectangle
never publishes the first. It shares revision history with staged transactions, leaves no
open transaction on refusal, and leaves images, cursors, erases, and larger batches on
BEGIN/stage/COMMIT. Owner placement replay still sends individual updates, and scene
atomicity does not promise vblank sync.

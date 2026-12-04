//! Experimental local-world protocol. Children can address only their own view.
//! Ordinary requests hide parent coordinates, global IDs, siblings, and tree
//! depth. An explicit producer grant also exposes its allowed input bounds,
//! without turning the connection into an owner endpoint.
pub type Packet = [u64; 8];
/// Child funding request: five resource increments (private pages, reader pages,
/// channels, child slots, physical frames), then two zero words. The immediate
/// owner may grant or refuse it, and may ask its own owner for any shortfall.
/// Success transfers all five amounts atomically on this edge; earlier parent
/// grants may stay reserved after a downstream refusal. Never inspects global
/// budgets or retries automatically after transport failure.
pub const FUND: u64 = 25;
pub const VIEW: u64 = 1;
pub const NEXT: u64 = 2;
pub const PAINT: u64 = 3; // epoch, owned surface handle, local x,y,width,height,rgb
pub const ERASE: u64 = 4; // epoch, owned surface handle,0,0,0,0,0 (release)
/// Returns the local view and one event; the response tag holds pointer buttons and MORE.
pub const POLL: u64 = 5;
/// Tagged snapshot request: [POLL_TAGGED, nonzero u32 id, 0..]. The reply keeps
/// POLL's payload, with word 0 packing id in the high 32 bits and signed i32
/// status in the low 32 bits. IDs are local to one connection, grant no rights,
/// and must not wrap or repeat on it. Matrix clients may overlap one tagged poll
/// with one presentation request, reserving u32::MAX (used by negative untagged
/// status). Providers hold both replies under backpressure; other untagged calls
/// stay serialized. Serial clients may still use u32::MAX.
pub const POLL_TAGGED: u64 = 26;
pub fn tag_poll(mut reply: Packet, id: u32) -> Packet {
    reply[0] = ((id as u64) << 32) | (reply[0] as u32 as u64);
    reply
}
pub fn untag_poll(mut reply: Packet, id: u32) -> Option<Packet> {
    if id == 0 || (reply[0] >> 32) != id as u64 {
        return None;
    }
    reply[0] = reply[0] as u32 as i32 as i64 as u64;
    Some(reply)
}
pub const MORE: u64 = 1 << 16;
/// POLL word 4 bit 55: the owner wants no new frames right now. This is a
/// cooperative hint, not suspension, input revocation, a visibility guarantee,
/// or a promise to display future frames. It hides sibling identity and global
/// fullscreen state. Ordinary wakes signal changes; re-read POLL. View epochs
/// and surface grants do not change.
pub const NO_FRAMES: u64 = 1 << 55;
/// POLL word 4 bit 54: the owner requested a frame that needs acknowledgment.
/// Query FRAME_DEMAND for the ticket, publish content, then send FRAME_READY.
/// This is a producer handshake, not permission to capture other output.
pub const FRAME_REQUESTED: u64 = 1 << 54;
/// [FRAME_DEMAND, view epoch, 0..] -> [0, epoch, pending ticket or zero, 0..].
pub const FRAME_DEMAND: u64 = 49;
/// [FRAME_READY, view epoch, ticket, 0..]. After prior publish replies succeed,
/// the source acknowledges its accepted scene. The provider pins that scene
/// before dispatching a later publish. This signals cooperative freshness, not
/// proof of new work, a display fence, or access to unmasked backing. Stale
/// tickets fail.
pub const FRAME_READY: u64 = 50;
/// Receiver preference: [op, view epoch, local pointer channel, mode, 0..].
/// Applies only while this view is that pointer's hover or drag target. It
/// cannot change focus, capture input, confine motion, or hide another target's
/// cursor. Cached for this view and channel until cancelled or rebound.
pub const CURSOR_PREFERENCE: u64 = 51;
pub const CURSOR_DEFAULT: u64 = 0;
pub const CURSOR_HIDDEN: u64 = 1;

pub fn poll_frames(reply: Packet) -> bool {
    reply[0] == 0 && reply[1] != 0 && reply[2] != 0 && reply[3] != 0 && reply[4] & NO_FRAMES == 0
}
/// Experimental multiplexed input: nonzero u32 stream names scoped to one
/// connection and view, not process IDs or injection rights. NEXT word 6 and
/// POLL word 5's high 32 bits carry the stream; names never repeat in a view.
/// NONE and GROUP_RETIRED use stream 0; GROUP_RETIRED keeps its group name.
/// Current lab limits: 4 streams, 16 queued events each, plus 1 slot for a
/// keyboard-cancel marker. NEXT word 7 and POLL tag bits 17..31 carry the
/// child-local focus group. Channels in one group keep independent buttons and
/// capture; delivery preserves order within a group and drains separate groups
/// fairly without cross-group order. CANCEL clears held state on that stream;
/// the sender suppresses residual holds until release, so do not wait for a
/// release after CANCEL. A new view epoch resets all streams. RETIRED closes
/// one channel permanently; GROUP_RETIRED follows once every channel in that
/// group retires. Drop local state on these markers instead of reusing old names.
/// Includes owner registration, per-child producer quotas, offered services,
/// and a scoped binding directory.
pub const INPUT_STREAMS: usize = 4;
pub const INPUT_GROUPS: usize = 4;
/// Authenticated single-source adapter; grants children no ambient rights.
pub const SINGLE_INPUT_STREAM: u32 = 1;
pub fn poll_event(reply: Packet) -> Packet {
    [
        reply[0],
        reply[1],
        reply[5] & 255,
        reply[6],
        reply[7],
        (reply[5] >> 8) & 7,
        reply[5] >> 32,
        (reply[5] >> 17) & 0x7fff,
    ]
}
pub fn poll_view(mut reply: Packet) -> Packet {
    reply[4] &= VALID_KEY_MASK;
    reply[5..].fill(0);
    reply
}
/// Input-service adapter selector; the matrix takes its role from its startup environment.
pub const SOURCE_MODE: u64 = 0x4d415452;
pub const READ_PIXEL: u64 = 108; // root owner diagnostic only: x,y
pub const NONE: u64 = 0;
pub const POINTER: u64 = 1;
pub const KEY: u64 = 2;
pub const CANCEL: u64 = 3;
/// Clears this stream's held keys; pointer holds and capture survive.
pub const CANCEL_KEYS: u64 = 4;
/// Permanently ends this channel, clearing held keys and buttons and dropping
/// queued events. Receivers must drop its state and never map a later channel
/// to it; names never repeat in a view.
pub const RETIRED: u64 = 5;
/// Ends a focus group after all its channels retire. Channel is 0 and the group
/// field names the retired group; replacements get fresh names.
pub const GROUP_RETIRED: u64 = 6;
/// Sent once before a described channel's first event: x and y hold two
/// little-endian label words, and value holds controls (`input::description`).
/// Stored apart from the event queue and never repeated per event. It is not
/// input, hardware origin, or a credential. Undescribed channels stay valid
/// with UNKNOWN descriptions.
pub const DESCRIBED: u64 = 7;
pub const KEY_MASK: u64 = 0x1f; // Existing navigation-only grants.
pub const VALID_KEY_MASK: u64 = crate::input::KEY_MASK;
// Owner connection only. Child requests with these opcodes are always denied.
pub const BIND: u64 = 100; // width,height,key_mask; physical/root adapter only
pub const PLACE: u64 = 101; // local child slot,x,y,width,height,key_mask
pub const REVOKE: u64 = 102; // local child slot
pub const POINTER_SOURCE: u64 = 103; // x,y,buttons; physical/root adapter only
pub const KEY_SOURCE: u64 = 104; // key,state; physical/root adapter only
pub const HEALTH: u64 = 105;
/// Owner-only input lifecycle commands; ordinary client connections cannot call
/// them. CREATE replies [0, fresh local name, 0..]. Names grant no permissions.
pub const INPUT_GROUP_CREATE: u64 = 130; // all zero
pub const INPUT_GROUP_RELEASE: u64 = 131; // group,0..; BUSY while channels retain it
pub const INPUT_CHANNEL_CREATE: u64 = 132; // retained group,0..
pub const INPUT_CHANNEL_RETIRE: u64 = 133; // channel,0..; ends held/queued input
pub const INPUT_POINTER: u64 = 134; // registered channel,x,y,buttons,0..
pub const INPUT_KEY: u64 = 135; // registered channel,key,state,0..
pub const INPUT_SELECT: u64 = 136; // local group, child slot + 1 (zero clears),0..
/// Owner grant to a connected child: slot, channel quota, rights, reserved
/// inherited channels, reserved inherited groups, 0, 0. Reserves the quota at
/// once and creates one private focus group. Bounded delegation only, not
/// manifest-based service acquisition.
pub const INPUT_PRODUCER_GRANT: u64 = 137;
pub const INPUT_PRODUCER_REVOKE: u64 = 138; // slot,0..
/// Lets this producer's pointer presses select focus in its private group.
/// Grants no control over other groups, stacking, or sibling lists.
pub const PRODUCER_FOCUS: u64 = 1;
/// Granted child only. INFO returns status, generation, allowed input width,
/// height, key mask, channel quota, rights, 0. Channel ordinals are 1..quota
/// within this grant, separate from owner or recipient names. Regrant bumps
/// generation; geometry changes, revoke, or disconnect end the grant.
pub const PRODUCER_INFO: u64 = 40; // all zero
pub const PRODUCER_POINTER: u64 = 41; // generation,channel,x,y,buttons,0,0
pub const PRODUCER_KEY: u64 = 42; // generation,channel,key,state,0,0,0
pub const PRODUCER_RELEASE: u64 = 43; // generation,0..
/// Child sets its connection's max live input channels and groups:
/// [INPUT_CAPACITY, view epoch, channels, groups, 0..]. Success echoes
/// status, epoch, channels, groups, 0..; BUSY keeps old limits if active names
/// (including unread retirements) exceed the request. Limits survive view
/// changes on this connection, not reconnects. Deliveries over the limit fail
/// without changing focus or held state.
pub const INPUT_CAPACITY: u64 = 44;
/// Lists the caller's active input bindings in increasing local-name order:
/// [INPUT_DIRECTORY, view epoch, revision or 0 to start, after name, 0..].
/// Starting requires after=0. Reply: status, epoch, revision, name, group,
/// state, keys, 0. Name=0 ends the list with trailing zeros. A changed revision
/// returns BUSY: discard the snapshot and restart. Reading neither consumes nor
/// injects input and exposes only channels routed to this child, never a global
/// table. Revisions bump on open, retire, and RETIRED drain, triggering the
/// coalesced wake. CANCEL does not retire a channel. RETIRING rows stay until
/// drained; old snapshots grant no rights. A new view resets the directory;
/// revision exhaustion returns NO_MEMORY until a new view, never wrapping IDs.
/// INPUT_DESCRIPTION reads a row's immutable description at that revision. Keys
/// is the view's ceiling, not a promise that this channel sends them. Directory
/// rows grant no injection rights.
pub const INPUT_DIRECTORY: u64 = 46;
pub const CHANNEL_LIVE: u64 = 1;
pub const CHANNEL_RETIRING: u64 = 2;
/// Producer: generation, channel ordinal, label words 0 and 1, controls, 0, 0.
/// Set before any receiver binds; identical repeats succeed, while edits or
/// late first calls return BUSY. Labels grant no rights.
pub const PRODUCER_DESCRIBE: u64 = 47;
/// Receiver: view epoch, exact nonzero directory revision, local name, 0.. .
/// Reply: status, epoch, revision, name, label words 0 and 1, controls, 0.
/// BUSY restarts the snapshot; missing names return DENIED; unknown is zero.
/// Retiring rows keep their description until RETIRED drains.
pub const INPUT_DESCRIPTION: u64 = 48;
pub fn producer_operation(op: u64) -> bool {
    (PRODUCER_INFO..=PRODUCER_RELEASE).contains(&op) || op == PRODUCER_DESCRIBE
}
pub const SPAWN: u64 = 106; // local child slot, current launch index, loan bitmask, argument
pub const STOP: u64 = 107; // local child slot; return after complete subtree reclamation
/// Host to child on its control link before stopping it: [LOSS, 0..].
/// Reply: [0, loss, 0..]. Word 1 is the work the child would lose if stopped
/// now (0 means none); reserved words must be 0. Unresponsive children are kept.
/// A matrix queries all direct children asynchronously and returns a boolean
/// summary; unknown, busy, or error replies count as loss, and children are
/// never stopped by this query. Advisory only, not a freeze or commit barrier.
pub const LOSS: u64 = 121;
pub const MAX_EXTENT: u64 = 4096;
pub fn encode(words: Packet) -> [u8; 64] {
    let mut bytes = [0; 64];
    for (word, chunk) in words.iter().zip(bytes.chunks_exact_mut(8)) {
        chunk.copy_from_slice(&word.to_le_bytes());
    }
    bytes
}
pub fn decode(bytes: &[u8]) -> Option<Packet> {
    if bytes.len() != 64 {
        return None;
    }
    let mut words = [0; 8];
    for (word, chunk) in words.iter_mut().zip(bytes.chunks_exact(8)) {
        *word = u64::from_le_bytes(chunk.try_into().ok()?);
    }
    Some(words)
}
pub fn error(status: u64) -> Packet {
    [status, 0, 0, 0, 0, 0, 0, 0]
}

/// Owner runs a local executable in a dynamic child:
/// slot, image index, argument, channels, child slots, image mask, CPU ceiling.
pub const RUN: u64 = 109;
/// Owner-only frame allowance for the next RUN on an empty local slot.
/// Consumed even on failure; defaults to 256 frames per process account.
pub const RUN_MEMORY: u64 = 111; // slot, frames,0,0,0,0,0

/// Child requests: create a surface at a local stacking rank; query own limit.
pub const SURFACE_CREATE: u64 = 6; // epoch, rank,0,0,0,0,0; reply status, local handle
pub const SURFACE_INFO: u64 = 7; // all zero; reply status, allowance, allocated count
pub const MAX_SURFACES: usize = crate::display::composition::MATRIX_TILES;
/// Owner-only conserving split of the matrix's upstream surface limit.
pub const SURFACE_LIMIT: u64 = 110; // child slot, allowance,0,0,0,0,0
/// POLL packs the surface limit above the key mask in word 4.
pub const SURFACE_BITS: u32 = 56;

/// Same geometry as PAINT; word 7 is pixel stride, plus one sealed attachment.
/// RGBX little-endian u32 pixels; clipping preserves the original row stride.
pub const SURFACE_IMAGE: u64 = 8;
/// Draws a built-in arrow on an owned surface: epoch, name, x, y, w, h, rgb.
/// Bounds clip the fixed cursor shape without scaling. Normal stacking and
/// visibility apply; grants no input or identity rights.
pub const SURFACE_CURSOR: u64 = 45;

/// [op, view epoch, nonzero revision, 0..]. Stage up to MAX_SURFACES existing
/// surfaces with PAINT/ERASE/SURFACE_IMAGE/SURFACE_CURSOR; nothing shows until
/// COMMIT succeeds. Any rejected call poisons the batch; ABORT drops readers.
/// Repeating the latest COMMIT is idempotent on this connection and view epoch.
pub const PRESENT_BEGIN: u64 = 9;
pub const PRESENT_COMMIT: u64 = 10;
pub const PRESENT_ABORT: u64 = 11;
pub const PRESENT_LIMIT: usize = MAX_SURFACES;

/// Atomic publish of 1 or 2 rectangles in the BEGIN/COMMIT revision space.
/// Header: op, epoch, revision (24 bytes), then two 20-byte records: local name
/// u64, x/y/w/h u16, RGB u32 (little-endian). Unused record is all zero. No
/// buffers, erases, or allocation; names stay caller-local.
pub const PRESENT_RECTS: u64 = 13;

/// LAUNCH replies [0, slot, receipt, 0..]. A receipt names only the caller's
/// latest launch on that connection. Query [LAUNCH_STATUS, receipt, 0..] ->
/// [0, state, 0..]. Never exposes PIDs, fault addresses, other callers' work,
/// or later tasks in that slot.
pub const LAUNCH_STATUS: u64 = 17;
/// Delegated task management, separate from launch status. Query:
/// [MANAGED_TASK, 0..] -> [0, ticket, 0..]; 0 means the slot is empty. Tickets
/// are local to the manager's endpoint and name one exact task, never a PID or
/// later occupant. [TERMINATE_TASK, ticket, 0..] kills that subtree without a
/// LOSS check; the manager handles any user confirmation. Missing or revoked
/// grants and stale tickets fail.
pub const MANAGED_TASK: u64 = 18;
pub const TERMINATE_TASK: u64 = 19;
pub const LAUNCH_RUNNING: u64 = 1;
/// The task returned zero.
pub const LAUNCH_EXITED: u64 = 2;
/// The task faulted or returned nonzero; details stay with its owner.
pub const LAUNCH_FAILED: u64 = 3;
/// The owner cancelled the task.
pub const LAUNCH_STOPPED: u64 = 4;
pub fn rectangles(epoch: u64, revision: u64, updates: &[Packet]) -> Option<Packet> {
    if updates.is_empty() || updates.len() > 2 || epoch == 0 || revision == 0 {
        return None;
    }
    let (name, geometry, color) = rectangle_record(epoch, updates[0])?;
    let (second, second_geometry, second_color) = if updates.len() == 2 {
        rectangle_record(epoch, updates[1])?
    } else {
        (0, 0, 0)
    };
    if second == name {
        return None;
    }
    // Two 20-byte records span the last three u64 words; all names keep 64 bits.
    Some([
        PRESENT_RECTS,
        epoch,
        revision,
        name,
        geometry,
        color | (second << 32),
        (second >> 32) | (second_geometry << 32),
        (second_geometry >> 32) | (second_color << 32),
    ])
}
fn rectangle_record(epoch: u64, p: Packet) -> Option<(u64, u64, u64)> {
    if p[0] != PAINT || p[1] != epoch || p[2] == 0 || p[7] > 0xff_ffff {
        return None;
    }
    let mut geometry = 0;
    for i in 0..4 {
        if p[3 + i] > u16::MAX as u64 {
            return None;
        }
        geometry |= p[3 + i] << (i * 16);
    }
    Some((p[2], geometry, p[7]))
}
fn rectangle_fields(epoch: u64, name: u64, geometry: u64, color: u64) -> Packet {
    [
        PAINT,
        epoch,
        name,
        geometry & 0xffff,
        (geometry >> 16) & 0xffff,
        (geometry >> 32) & 0xffff,
        geometry >> 48,
        color,
    ]
}
pub fn rectangle_updates(p: Packet) -> Option<([Packet; 2], usize)> {
    if p[0] != PRESENT_RECTS {
        return None;
    }
    let mut updates = [
        rectangle_fields(p[1], p[3], p[4], p[5] & 0xffff_ffff),
        rectangle_fields(
            p[1],
            (p[5] >> 32) | (p[6] << 32),
            (p[6] >> 32) | (p[7] << 32),
            p[7] >> 32,
        ),
    ];
    let count = if updates[1][2] == 0 { 1 } else { 2 };
    // Re-encoding checks ranges, distinct names, epoch/revision and zero padding.
    if rectangles(p[1], p[2], &updates[..count]) != Some(p) {
        return None;
    }
    if count == 1 {
        updates[1] = [0; 8];
    }
    Some((updates, count))
}

/// Child-local storage binding: [INFO, 0..0, deadline] -> [0, revision, realm, 0..].
/// Deadline 0 uses the adapter's default; refreshes keep an earlier bound.
/// Storage packets use storage.rs's layout with opcode
/// (revision << STORAGE_SCOPE_BITS) | (STORAGE_BASE + storage opcode).
/// No root selector crosses the child link. A binding grants a realm: the
/// subtree under the scope object, or all of the matrix's own realm when scope
/// is 0. The matrix stamps the granted scope into free scope words. A full
/// packet needs an upstream containment check before folding; see storage.rs
/// and the platform Scopes coordinator. Every request keeps its absolute
/// deadline in word 7 across all hops.
pub const STORAGE_INFO: u64 = 12;
pub const STORAGE_BASE: u64 = 256;
pub const STORAGE_SCOPE_BITS: u32 = 16;
/// Owner-only: [GRANT, child slot, source slot, scope object, 0..] and
/// [REVOKE, child, 0..]. Siblings cannot share a source; revoke aborts pending
/// transactions. Scope 0 grants the matrix's entire realm.
pub const STORAGE_GRANT: u64 = 113;
pub const STORAGE_REVOKE: u64 = 114;
/// Root-owner diagnostic: retired provider-stream bitmask in word 1.
/// Never reconnects, grants rights, or exposes state to children.
pub const STORAGE_STATUS: u64 = 115;
pub const RUN_PAGES: u64 = 112; // owner: slot, private pages, reader pages; rest zero
/// Owner-only: run a program stored in this matrix's realm. [RUN_OBJECT, slot,
/// object, scope, argument, channels, child slots, CPU ceiling]. The matrix
/// reads the object via its own binding, starts it with `argument` as its
/// second entry argument, and grants `scope` as its realm (the object itself so
/// state nests under its code, or 0 for the matrix's whole realm). The root
/// adapter reads from its first provider root. RUN_PAGES and RUN_MEMORY stage
/// budgets just like RUN. Replies once started or with the provider's refusal.
pub const RUN_OBJECT: u64 = 117;
/// Owner-only policy for child LAUNCH calls into a slot:
/// [LAUNCH_POLICY, slot, private pages, reader pages, channels, child slots,
/// CPU ceiling, surfaces], and [LAUNCH_PLACE, slot, x, y, width, height, key
/// mask, 0] for its placement. Slots without a policy refuse launches. A
/// launched child gets its own object as its realm.
pub const LAUNCH_POLICY: u64 = 118;
pub const LAUNCH_PLACE: u64 = 119;
/// Owner-only: [STORAGE_BINDING, slot, 0..] -> [0, source, scope] of the
/// child's active storage binding, or DENIED if unbound.
pub const STORAGE_BINDING: u64 = 120;
/// Owner policy for store launches: [LAUNCH_IMPORTS, slot, import mask, 0..].
/// Defaults to imports::ALL and never affects a running child. LAUNCH's second
/// word is a withholding mask intersected with this policy; callers can remove
/// offers, never add them. Undeclared imports are withheld; missing required or
/// incompatible imports fail launch.
pub const LAUNCH_IMPORTS: u64 = 139;
/// Monotonic ticks a matrix waits for one forwarded storage call before
/// retiring its provider stream (12 s at 100 Hz). Large scoped copies can grow
/// the disk extent; nested forwards share the client's 2400-tick absolute bound.
/// Program reads use a bounded multi-step flow. Failure bound, not latency target.
pub const STORAGE_DEADLINE_TICKS: u64 = 1200;

/// Restore the storage grants this matrix recorded for its own children.
pub const RESTORE_STORAGE: u64 = 123;

/// Owner-only lookup: words 1..5 contain a zero-padded relative path (32 bytes).
pub const RESOLVE_PATH: u64 = 124;
/// Owner-only: [MANAGEMENT_GRANT, manager slot, target slot + 1, 0..]. Target 0
/// revokes. Needs a live manager and a distinct target slot. Tied to that
/// connection instance; reconnects do not inherit it.
pub const MANAGEMENT_GRANT: u64 = 125;
/// Owner-only: [LAUNCH_IMAGES, slot, executable mask, 0..]. Explicit executable
/// grants for future store launches in this slot; defaults to none. Never adds
/// code rights to a running child or changes its realm.
pub const LAUNCH_IMAGES: u64 = 126;

#[cfg(test)]
mod rectangle_tests {
    use super::*;
    #[test]
    fn rectangle_packets_preserve_local_names_and_reject_aliasing_or_truncation() {
        let a = [PAINT, 7, u64::MAX, 65535, 2, 0, 4096, 0xffffff];
        let b = [PAINT, 7, 0x123456789abcdef, 0, 1, 2, 3, 4];
        for updates in [&[a][..], &[a, b][..]] {
            let packed = rectangles(7, 9, updates).unwrap();
            let (decoded, count) = rectangle_updates(packed).unwrap();
            assert_eq!(&decoded[..count], updates);
        }
        let bytes = encode(rectangles(7, 9, &[a, b]).unwrap());
        assert_eq!(&bytes[44..52], &b[2].to_le_bytes());
        assert_eq!(&bytes[52..60], &[0, 0, 1, 0, 2, 0, 3, 0]);
        assert!(rectangles(7, 9, &[a, a]).is_none());
        let mut bad = a;
        bad[3] = 65536;
        assert!(rectangles(7, 9, &[bad]).is_none());
        let mut bad = rectangles(7, 9, &[a]).unwrap();
        bad[7] = 1;
        assert!(rectangle_updates(bad).is_none());
    }
}

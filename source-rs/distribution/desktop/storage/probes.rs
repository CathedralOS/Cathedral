//! Tests scope isolation, stale bindings, replacement, sharing, realm
//! narrowing, and running programs from storage over real IPC. Object 1 in
//! root 0 is the harness-installed program; all others are created here.
use super::*;
pub(super) fn delegation(f: &mut Fixture) {
    assert_eq!(listing(f, 2), Err(abi::DENIED));
    grant(f);
    assert_eq!(
        f.query(0, [wire::STORAGE_GRANT, 1, 0, 0, 0, 0, 0, 0]),
        wire::error(abi::BUSY)
    );
    f.owner(0, [wire::STORAGE_GRANT, 1, 1, 0, 0, 0, 0, 0]);
    assert_eq!(
        f.query(1, [wire::STORAGE_GRANT, 1, 1, 0, 0, 0, 0, 0]),
        wire::error(abi::DENIED)
    );
    // Root 0 holds only the installed program; root 1 is empty.
    assert_eq!(listing(f, 2).unwrap()[1..3], [1, 1]);
    assert_eq!(listing(f, 3).unwrap()[1], 0);
    let nested = publish(f, 2, 0, 0, b"nested root").unwrap();
    assert_eq!((nested.object, nested.revision), (2, 1));
    // Siblings stay isolated: the outside root is empty and starts its own IDs.
    assert_eq!(listing(f, 3).unwrap()[1], 0);
    assert_eq!(text(f, 3, 1), Err(store::MISSING));
    let outside = publish(f, 3, 0, 0, b"outside root").unwrap();
    assert_eq!(outside.object, 1);
    expect(text(f, 2, 2).unwrap(), b"nested root");
    expect(text(f, 3, 1).unwrap(), b"outside root");
    assert_eq!(
        f.query(2, [wire::STORAGE_GRANT, 0, 1, 0, 0, 0, 0, 0]),
        wire::error(abi::DENIED)
    );
}
pub(super) fn revocation(f: &mut Fixture) {
    // Revoke and regrant the leaf without an INFO refresh: its old binding
    // number must not work under the new grant.
    f.owner(1, [wire::STORAGE_REVOKE, 0, 0, 0, 0, 0, 0, 0]);
    f.owner(1, [wire::RESTORE_STORAGE, 0, 0, 0, 0, 0, 0, 0]);
    assert_eq!(text(f, 2, 2), Err(abi::DENIED));
    f.owner(1, [wire::STORAGE_GRANT, 0, 0, 0, 0, 0, 0, 0]);
    assert_eq!(
        f.query(2, [wire::STORAGE_BASE + store::HEAD, 2, 0, 0, 0, 0, 0, 0]),
        wire::error(abi::DENIED)
    );
    expect(text(f, 2, 2).unwrap(), b"nested root");
    // Revoking a parent's grant cuts off its child; regranting the parent does
    // not automatically restore the child.
    f.owner(0, [wire::STORAGE_REVOKE, 0, 0, 0, 0, 0, 0, 0]);
    f.owner(0, [wire::RESTORE_STORAGE, 0, 0, 0, 0, 0, 0, 0]);
    // Restore keeps the outside child on source 1; it cannot switch to root 0.
    expect(text(f, 3, 1).unwrap(), b"outside root");
    assert_eq!(publish(f, 2, 2, 1, b"must fail"), Err(abi::DENIED));
    f.owner(0, [wire::STORAGE_GRANT, 0, 0, 0, 0, 0, 0, 0]);
    assert_eq!(text(f, 2, 2), Err(abi::DENIED));
    f.owner(1, [wire::STORAGE_GRANT, 0, 0, 0, 0, 0, 0, 0]);
    expect(text(f, 2, 2).unwrap(), b"nested root");
    // Stale revisions never overwrite; failed writes leave no trace.
    assert_eq!(publish(f, 2, 2, 7, b"stale"), Err(abi::WOULD_BLOCK));
    expect(text(f, 2, 2).unwrap(), b"nested root");
}
pub(super) fn replacement(f: &mut Fixture) {
    // Replacing a child gives the new leaf no automatic storage grant.
    f.owner(1, [wire::STOP, 0, 0, 0, 0, 0, 0, 0]);
    f.owner(1, [wire::SPAWN, 0, 0, 0, 0, 0, 0, 0]);
    f.owner(1, [wire::RESTORE_STORAGE, 0, 0, 0, 0, 0, 0, 0]);
    assert_eq!(text(f, 2, 2), Err(abi::DENIED));
    f.owner(1, [wire::STORAGE_GRANT, 0, 0, 0, 0, 0, 0, 0]);
    expect(text(f, 2, 2).unwrap(), b"nested root");
    expect(text(f, 3, 1).unwrap(), b"outside root");
}
pub(super) fn sharing(f: &mut Fixture) {
    // Copy across two hops: new ID, revision 1, matching bytes, and the
    // original's revision stays unchanged.
    let copy = copy(f, 2, 2, 1, 0).unwrap();
    assert_eq!((copy.object, copy.revision, copy.length), (3, 1, 11));
    expect(text(f, 2, 3).unwrap(), b"nested root");
    let edited = publish(f, 2, 3, 1, b"nested copy").unwrap();
    assert_eq!(edited.revision, 2);
    expect(text(f, 2, 2).unwrap(), b"nested root");
    expect(text(f, 2, 3).unwrap(), b"nested copy");
    let ids = listing(f, 2).unwrap();
    assert_eq!(ids[1..5], [3, 1, 2, 3]);
    assert_eq!(listing(f, 3).unwrap()[1], 1);
    assert_eq!(super::copy(f, 2, 9, 1, 0), Err(store::MISSING));
}
pub(super) fn attenuation(f: &mut Fixture) {
    // A root holder creates an empty subtree root, then the owner grants the
    // nested matrix only that subtree.
    let realm = publish(f, 2, 0, 0, b"").unwrap();
    assert_eq!((realm.object, realm.revision, realm.length), (4, 1, 0));
    let realm = realm.object;
    // With that subtree, the nested matrix and leaf see only it; out-of-scope
    // and missing objects both fail with DENIED.
    regrant_scoped(f, realm);
    assert_eq!(listing(f, 2).unwrap()[1], 0);
    assert_eq!(text(f, 2, 2), Err(abi::DENIED));
    assert_eq!(text(f, 2, 99), Err(abi::DENIED));
    let inside = publish(f, 2, 0, 0, b"inside realm").unwrap();
    assert_eq!((inside.object, inside.revision), (5, 1));
    assert_eq!(listing(f, 2).unwrap()[1..3], [1, 5]);
    // Copies cannot cross the scope boundary, and the leaf cannot widen it: a
    // full packet folds only after passing a containment check.
    assert_eq!(copy(f, 2, 2, 1, realm), Err(abi::DENIED));
    assert_eq!(copy(f, 2, 5, 1, 0), Err(abi::DENIED));
    assert_eq!(
        f.query(2, [wire::STORAGE_BASE + store::HEAD, 5, 0, 0, 0, 5, 0, 0])[0],
        0
    );
    assert_eq!(
        f.query(2, [wire::STORAGE_BASE + store::HEAD, 5, 0, 0, 0, 2, 0, 0]),
        wire::error(abi::DENIED)
    );
    assert_eq!(
        f.query(2, [wire::STORAGE_BASE + store::HEAD, 5, 0, 0, 0, 5, 2, 0]),
        wire::error(abi::DENIED)
    );
    assert_eq!(
        f.query(2, [wire::STORAGE_BASE + store::HEAD, 5, 0, 0, 0, 5, 5, 0])[0],
        0
    );
    assert_eq!(
        f.query(2, [wire::STORAGE_BASE + store::HEAD, 5, 0, 0, 0, 0, 0, 1]),
        wire::error(abi::TIMED_OUT)
    );
    // Reject an already-expired request before touching or retiring upstream IPC.
    assert_eq!(
        f.query(2, [wire::STORAGE_BASE + store::HEAD, 5, 0, 0, 0, 0, 0, 0])[0],
        0
    );
    // A subtree cannot copy into itself.
    assert_eq!(copy_tree(f, 2, realm, 1, realm), Err(abi::INVALID_ARGUMENT));
    // Back on the full root, copy the subtree: original and copy share bytes,
    // edits stay separate, and non-empty subtrees cannot be deleted.
    regrant_scoped(f, 0);
    assert_eq!(
        store::Reply::decode(&request(
            f,
            2,
            store::Request::new(store::DELETE, realm, 1, 0, 0),
            &[]
        )),
        Err(abi::BUSY)
    );
    let copied = copy_tree(f, 2, realm, 1, 0).unwrap();
    assert_eq!((copied.object, copied.revision), (6, 1));
    regrant_scoped(f, copied.object);
    assert_eq!(listing(f, 2).unwrap()[1..3], [1, 7]);
    expect(text(f, 2, 7).unwrap(), b"inside realm");
    assert_eq!(publish(f, 2, 7, 1, b"inside copy").unwrap().revision, 2);
    regrant_scoped(f, realm);
    expect(text(f, 2, 5).unwrap(), b"inside realm");
    assert_eq!(text(f, 2, 7), Err(abi::DENIED));
    regrant_scoped(f, 0);
    assert_eq!(listing(f, 2).unwrap()[1..7], [5, 1, 2, 3, 4, 6]);
}
pub(super) fn launching(f: &mut Fixture) {
    // Root runs the installed program in the sibling's slot, granting its own
    // object subtree as its realm: it can read its code and create children,
    // sees nothing beside it, and cannot overwrite or delete its code.
    f.owner(0, [wire::STOP, 1, 0, 0, 0, 0, 0, 0]);
    f.owner(0, [wire::RUN_PAGES, 1, 4, 4, 0, 0, 0, 0]);
    assert_eq!(
        f.query(0, [wire::RUN_OBJECT, 1, 99, 99, 0, 3, 0, 0]),
        wire::error(store::MISSING)
    );
    f.owner(0, [wire::RUN_OBJECT, 1, 1, 1, 0, 3, 0, 0]);
    assert_eq!(realm(f, 3), Ok(1));
    assert_eq!(listing(f, 3).unwrap()[1], 0);
    expect(prefix(f, 3, 1, 4).unwrap(), b"\x7fELF");
    let state = publish(f, 3, 0, 0, b"program state").unwrap();
    assert_eq!((state.object, state.revision), (8, 1));
    assert_eq!(listing(f, 3).unwrap()[1..3], [1, 8]);
    assert_eq!(text(f, 3, 2), Err(abi::DENIED));
    assert_eq!(publish(f, 3, 1, 1, b"code"), Err(abi::DENIED));
    assert_eq!(
        store::Reply::decode(&request(
            f,
            3,
            store::Request::new(store::DELETE, 1, 1, 0, 0),
            &[]
        )),
        Err(abi::DENIED)
    );
    // The full-root holder still sees the program and its child state.
    assert_eq!(listing(f, 2).unwrap()[1..7], [5, 1, 2, 3, 4, 6]);
}
pub(super) fn sibling(f: &mut Fixture) {
    // The program copies itself inside its realm and asks its host to launch
    // the copy as a sibling. The host reads it under the caller's scope, starts
    // it in the open slot, and grants it the copy's subtree. The kernel rejects
    // non-programs; the provider rejects objects outside the caller's realm.
    let copy = copy(f, 3, 1, 1, 1).unwrap();
    assert_eq!((copy.object, copy.revision), (9, 1));
    assert_eq!(
        f.query(3, [wire::LAUNCH, 9, 0, 0, 0, 0, 0, 0]),
        wire::error(abi::BUSY)
    );
    f.owner(0, [wire::STOP, 0, 0, 0, 0, 0, 0, 0]);
    assert_eq!(
        f.query(3, [wire::LAUNCH, 9, 0, 0, 0, 0, 0, 0]),
        wire::error(abi::DENIED)
    );
    f.owner(0, [wire::LAUNCH_POLICY, 0, 4, 4, 3, 0, 0, 0]);
    // A child cannot supply missing required storage. Refusals happen before
    // start and keep funding intact for retry.
    let imports = cathedral_platform_contracts::imports::INTERACTION;
    f.owner(0, [wire::LAUNCH_IMPORTS, 0, imports, 0, 0, 0, 0, 0]);
    assert_eq!(
        f.query(3, [wire::LAUNCH, 9, 0, 0, 0, 0, 0, 0]),
        wire::error(cathedral_platform_contracts::imports::MISSING)
    );
    assert_eq!(
        f.query(3, [wire::LAUNCH_IMPORTS, 0, 3, 0, 0, 0, 0, 0]),
        wire::error(abi::DENIED)
    );
    f.owner(
        0,
        [
            wire::LAUNCH_IMPORTS,
            0,
            cathedral_platform_contracts::imports::ALL,
            0,
            0,
            0,
            0,
            0,
        ],
    );
    assert_eq!(
        f.query(
            3,
            [
                wire::LAUNCH,
                9,
                cathedral_platform_contracts::imports::STORAGE,
                0,
                0,
                0,
                0,
                0
            ]
        ),
        wire::error(cathedral_platform_contracts::imports::MISSING)
    );
    assert_eq!(
        f.query(
            3,
            [
                wire::LAUNCH,
                9,
                !cathedral_platform_contracts::imports::SUPPORTED,
                0,
                0,
                0,
                0,
                0
            ]
        ),
        wire::error(abi::INVALID_ARGUMENT)
    );

    assert_eq!(
        f.query(3, [wire::LAUNCH, 8, 0, 0, 0, 0, 0, 0]),
        wire::error(abi::BAD_EXECUTABLE)
    );
    assert_eq!(
        f.query(3, [wire::LAUNCH, 2, 0, 0, 0, 0, 0, 0]),
        wire::error(abi::DENIED)
    );
    // This headless host has no surface budget. Placement failure must clean up
    // the started child and its funding rather than leave an invisible app.
    f.owner(0, [wire::LAUNCH_POLICY, 0, 4, 4, 3, 0, 0, 1]);
    for _ in 0..3 {
        assert_eq!(
            f.query(3, [wire::LAUNCH, 9, 0, 0, 0, 0, 0, 0]),
            wire::error(abi::NO_MEMORY)
        );
        assert_eq!(
            f.query(3, [wire::LAUNCH_STATUS, 1, 0, 0, 0, 0, 0, 0]),
            wire::error(abi::DENIED)
        );
    }
    f.owner(0, [wire::LAUNCH_POLICY, 0, 4, 4, 3, 0, 0, 0]);
    let launched = f.query(3, [wire::LAUNCH, 9, 0, 0, 0, 0, 0, 0]);
    assert_eq!(launched, [0, 0, 1, 0, 0, 0, 0, 0]);
    assert_eq!(
        f.query(3, [wire::LAUNCH_STATUS, 1, 0, 0, 0, 0, 0, 0])[1],
        wire::LAUNCH_RUNNING
    );
    assert_eq!(
        f.query(1, [wire::LAUNCH_STATUS, 1, 0, 0, 0, 0, 0, 0]),
        wire::error(abi::DENIED)
    );
    assert_eq!(realm(f, 1), Ok(9));
    let state = publish(f, 1, 0, 0, b"sibling state").unwrap();
    assert_eq!((state.object, state.revision), (10, 1));
    assert_eq!(text(f, 1, 8), Err(abi::DENIED));
    assert_eq!(listing(f, 3).unwrap()[1..4], [2, 8, 9]);
    // The launcher asks to close its sibling; the host queries the sibling
    // over the same forwarded control link, so the leaf asks asynchronously and
    // the owner reads the reply afterward.
    f.owner(3, [leaf::DETACHED_PROBE, wire::CLOSE, 0, 0, 0, 0, 0, 0]);
    assert_eq!(f.query(3, [leaf::LAST_PROBE, 0, 0, 0, 0, 0, 0, 0]), [0; 8]);
    assert_eq!(
        f.query(3, [wire::LAUNCH_STATUS, 1, 0, 0, 0, 0, 0, 0])[1],
        wire::LAUNCH_STOPPED
    );
    // The next launch invalidates the old receipt; a later owner-started task
    // must not inherit or expose its status.
    assert_eq!(
        f.query(3, [wire::LAUNCH, 9, 0, 0, 0, 0, 0, 0]),
        [0, 0, 2, 0, 0, 0, 0, 0]
    );
    assert_eq!(
        f.query(3, [wire::LAUNCH_STATUS, 1, 0, 0, 0, 0, 0, 0]),
        wire::error(abi::DENIED)
    );
    assert_eq!(
        f.query(3, [wire::LAUNCH_STATUS, 2, 0, 0, 0, 0, 0, 0])[1],
        wire::LAUNCH_RUNNING
    );
    f.owner(1, [leaf::DROP_CONTROL_PROBE, 0, 0, 0, 0, 0, 0, 0]);
    assert_eq!(
        f.query(1, [wire::HEALTH, 0, 0, 0, 0, 0, 0, 0]),
        wire::error(abi::BUSY)
    );
    f.owner(3, [leaf::DETACHED_PROBE, wire::CLOSE, 0, 0, 0, 0, 0, 0]);
    assert_eq!(
        f.query(3, [leaf::LAST_PROBE, 0, 0, 0, 0, 0, 0, 0]),
        wire::error(abi::BUSY)
    );
    assert_eq!(
        f.query(3, [wire::LAUNCH_STATUS, 2, 0, 0, 0, 0, 0, 0])[1],
        wire::LAUNCH_RUNNING
    );
    f.owner(0, [wire::STOP, 0, 0, 0, 0, 0, 0, 0]);
    assert_eq!(
        f.query(3, [wire::LAUNCH, 9, 0, 0, 0, 0, 0, 0]),
        [0, 0, 3, 0, 0, 0, 0, 0]
    );
    f.owner(1, [leaf::DROP_LOSS_REPLY_PROBE, 0, 0, 0, 0, 0, 0, 0]);
    f.owner(3, [leaf::DETACHED_PROBE, wire::CLOSE, 0, 0, 0, 0, 0, 0]);
    assert_eq!(
        f.query(3, [leaf::LAST_PROBE, 0, 0, 0, 0, 0, 0, 0]),
        wire::error(abi::BUSY)
    );
    assert_eq!(
        f.query(3, [wire::LAUNCH_STATUS, 3, 0, 0, 0, 0, 0, 0])[1],
        wire::LAUNCH_RUNNING
    );
    // Owner health checks also report BUSY instead of claiming the task died.
    assert_eq!(
        f.query(1, [wire::HEALTH, 0, 0, 0, 0, 0, 0, 0]),
        wire::error(abi::BUSY)
    );
    f.owner(0, [wire::STOP, 0, 0, 0, 0, 0, 0, 0]);
    assert_eq!(
        f.query(3, [wire::LAUNCH, 9, 0, 0, 0, 0, 0, 0]),
        [0, 0, 4, 0, 0, 0, 0, 0]
    );
    f.owner(1, [leaf::LOSS_PROBE, 0, 150, 0, 0, 0, 0, 0]);
    f.owner(3, [leaf::DETACHED_PROBE, wire::CLOSE, 0, 0, 0, 0, 0, 0]);
    f.owner(0, [wire::STOP, 0, 0, 0, 0, 0, 0, 0]);
    assert_eq!(f.query(3, [leaf::LAST_PROBE, 0, 0, 0, 0, 0, 0, 0]), [0; 8]);
    assert_eq!(
        f.query(3, [wire::LAUNCH, 9, 0, 0, 0, 0, 0, 0]),
        [0, 0, 5, 0, 0, 0, 0, 0]
    );
    f.owner(1, [leaf::EXIT_ON_LOSS_PROBE, 0, 0, 0, 0, 0, 0, 0]);
    assert_ne!(f.query(0, [wire::LOSS, 0, 0, 0, 0, 0, 0, 0]), [0; 8]);
    assert_eq!(
        f.query(3, [wire::LAUNCH_STATUS, 5, 0, 0, 0, 0, 0, 0])[1],
        wire::LAUNCH_EXITED
    );
    f.owner(0, [wire::RUN_PAGES, 0, 4, 4, 0, 0, 0, 0]);
    f.owner(0, [wire::RUN_OBJECT, 0, 9, 9, 0, 3, 0, 0]);
    assert_eq!(
        f.query(3, [wire::LAUNCH_STATUS, 5, 0, 0, 0, 0, 0, 0])[1],
        wire::LAUNCH_EXITED
    );
    assert_eq!(
        f.query(1, [wire::LAUNCH_STATUS, 5, 0, 0, 0, 0, 0, 0]),
        wire::error(abi::DENIED)
    );
    f.owner(0, [wire::STOP, 0, 0, 0, 0, 0, 0, 0]);
    assert_eq!(
        f.query(1, [wire::STORAGE_INFO, 0, 0, 0, 0, 0, 0, 0]),
        wire::error(abi::PEER_CLOSED)
    );
    f.owner(3, [leaf::DETACHED_PROBE, wire::CLOSE, 0, 0, 0, 0, 0, 0]);
    assert_eq!(
        f.query(3, [leaf::LAST_PROBE, 0, 0, 0, 0, 0, 0, 0]),
        wire::error(abi::PEER_CLOSED)
    );
}

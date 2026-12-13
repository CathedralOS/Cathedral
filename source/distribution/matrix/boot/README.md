# Boot Matrix

The [desktop profile](../../profile.json) starts this program first. Follow
[native/main.omg](native/main.omg) into [process/main.omg](process/main.omg)
and the [supervision loop](process/session.omg).

- [Admission](process/admission/admission.omg) starts the display service,
  [user session](../../desktop/session/README.md) and physical input. A failed
  attempt must return its resources before another attempt.
- [Audio](process/audio.omg) starts the optional AC'97 driver and mixer.
  Only the driver receives the device grant.
- [Storage](process/storage/persistence.omg) watches the provider across
  sessions. The [picker](process/signin/picker.omg) waits for readiness,
  [handoff](process/signin/handoff.omg) switches to the selected user and
  [lock](process/signin/lock.omg) coordinates suspension and unlock.
- [Recovery](process/admission/recovery.omg) draws the terminal restart
  screen through a new display connection if the session retry is exhausted.

[Probe entries](probes/) select fault scenarios at build time. The ordinary
entry has no fault injection enabled. See the
[session failure contract](../../../../wiki/spec/human_surface/compositor_and_seat.md#boot-matrix-and-session-failure).

# Owner questions

Only unresolved owner-level Cathedral semantic, compatibility, architecture,
or trust decisions belong here. Settled decisions live in the
[specification](wiki/spec/README.md); implementation work and deliberately
deferred research do not.

Before adding a question:

1. Name the concrete product or implementation requirement that is blocked.
2. Cite the specification owners and machine-readable contracts checked and
   found silent.
3. Separate the owner choice from ordinary engineering or extraction work.
4. State the viable choices, their invariant and compatibility consequences,
   and a recommended answer.

A missing specification page is not by itself an owner question. Neither is an
implementation difficulty. Record design conflicts and oddities as they are
encountered when they expose an owner choice affecting an active requirement
or architecture boundary. Ordinary documentation corrections can be fixed
directly; recommendations here remain proposals until accepted.

Questions are a mutable decision queue, not stable contract identities. Code,
tests, and settled documentation must cite the specification clause produced by
the answer rather than an owner-question number. Resolving a question updates
the specification and affected source contracts in the same change, then
removes the question. Git retains the discussion history.

Existing `Key Questions` and `Open Questions` in design chapters are design
inventory. They are not automatically owner questions under this narrower
standard.

## Open questions

### How should the seat recover after the live root Matrix exits?

The interactive shell needs a user-visible transition when its admitted root
exits after sign-in. A replacement can reopen persisted state, but drafts held
only by the exited process may already be lost. The [seat
specification](wiki/spec/human_surface/compositor_and_seat.md) requires a
protected recovery path and explicitly leaves restart policy open.
[Admission](source/distribution/desktop/shell/process/admission.omg) records
the display, input and root task handles. The [session
loop](source/distribution/desktop/shell/process/session.omg) uses the admitted
root peer. Neither contract chooses the post-exit user experience.

- **Recommended:** Present protected recovery controls, disclose possible
  draft loss, and offer an explicit return to sign-in. Starting a new session
  then requires a user action.
- Automatically relaunch once. This restores access with less interaction,
  but must disclose the new session and define what happens on a second exit.
- Keep the seat on a terminal recovery screen until an explicit restart.
  This preserves the failure state for inspection and delays interactive use.

Detecting exit, retiring stale handles, and keeping recovery input independent
of the failed root can proceed separately from this policy choice.

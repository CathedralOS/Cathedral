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

### Which actions should the seat offer after the live root Matrix exits?

The [session loop](source/distribution/desktop/shell/process/session.omg)
detects root exit, stops playback, retires storage and admits a display for
the static `SESSION ENDED` / `PLEASE RESTART` screen. The
[live recovery test](tools/boot-harness-rs/qemu-runner/qmp_desktop_live_recovery.omg)
checks that screen after a root failure. A new session can reopen persisted
state. Unsaved drafts held by the old session may already be lost.

The [seat specification](wiki/spec/human_surface/compositor_and_seat.md)
requires a protected recovery path and leaves restart policy open. The
remaining decision concerns the controls and disclosure on the terminal screen.

- **Recommended:** Explain the possible loss of drafts and offer a protected
  return to sign-in. Start a new session only on explicit user action.
- Automatically relaunch once, disclose that a new session has started and
  fall back to the terminal screen on another exit.
- Keep the current static terminal screen and require an external restart.

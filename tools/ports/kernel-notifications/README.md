# Kernel Notifications Omega Port Verification

Standalone verification harness for the pure-Omega port of Cathedral's kernel
core notifications (`source/kernel/core/notifications/`), mirroring every unit
test in `source-rs/kernel/core/notifications/tests.rs`:

1. Mixed-wait observers do not consume pending signals or survive task-slot reuse.
2. Early and late registration/signal coalescing never lose a signal.
3. Wake-one, wake-all, close/cancel races, and timeout-before-signal precedence.
4. Atomic `signal_and_wait` distinguishes pre-signal errors from wait outcomes.
5. Wait cancellation, wait withdrawal, and active-wait completion charge pinning.
6. Per-task handle scoping, creator exit survival, and monotonic name survival across reuse.
7. Invisible escrow enforcement, full recipient table refusal (`NOTIFY_HANDLES = 96`), and wrap-safe deadlines.

# Shared kernel mechanisms

The [machine session loop](../boot/uefi/runtime/execution/session_loop.omg) enters
[session](session/README.md) for decisions involving several resources.
[session.omg](session/session.omg) holds their shared state. Start with
[composition](session/composition.omg) for a new bundle, [admission](session/admission.omg)
for a child or [lifecycle](session/lifecycle.omg) for withdrawal and collection.

For a single resource follow its owner directly.

- [User tasks](user_tasks/README.md) own program geometry, account funding,
  device grants and supervision. [Kernel tasks](kernel_tasks/README.md) run
  under a separate execution model.
- [Memory](memory/README.md) accounts for frames. [Regions](user_tasks/regions.omg)
  track mappings and page ownership.
- [IPC](ipc/README.md) handles messages and endpoint lifetimes.
  [Notifications](notifications/README.md) signal work without carrying a message.
- [Scheduling](scheduler/README.md) selects runnable work.
  [Timing](timing/) tracks elapsed work.

See the [charter](CHARTER.md) for the dependency boundary.

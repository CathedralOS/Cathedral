# Stock distribution

The [profile](profile.json) selects the initial program and supplies the
images and grants it may use. Follow the lifetime of a desktop in order.

1. [Boot Matrix](matrix/boot/README.md) starts and supervises providers and the session.
2. [User session](desktop/session/README.md) owns sign-in and the selected user's Matrix.
   [Recovery](desktop/recovery/README.md) supplies a fallback UI.
3. [Installed Matrix](matrix/README.md) runs the user's workspace. A nested
   Matrix runs the same [process](matrix/process/README.md) behind a parent.
4. [Applications](applications/) own their behavior. For example, follow
   [Notes](applications/notes/README.md) from the editor through the storage client.

[Distribution libraries](libraries/) own shared UI. Reusable mechanisms and
protocols live in the [platform](../platform/README.md). [Labs](lab/) select
independent test compositions. The [hosted Windows workspace](../../tools/native-desktop/README.md)
has its own launch path.

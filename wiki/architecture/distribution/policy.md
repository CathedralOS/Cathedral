# Matrix decisions

[Distribution guide](index.md) · [Specification](../../spec/README.md)

## Matrix policy

[Source](../../../source/distribution/matrix/service/)

For the running desktop start with the [process turn](../../../source/distribution/matrix/process/program/main.omg).
The [process](workspace.md#matrix-process) holds live handles and enforces the order of
work. The [build plan](../../../source/distribution/matrix/native/build.omg) selects its entry.

This package also exposes individual decisions. Follow [child launch](../../../source/distribution/matrix/service/children/launch/main.omg)
for admission and placement, [resource offers](../../../source/distribution/matrix/service/children/launch/resources/main.omg)
for ceilings or [configuration](../../../source/distribution/matrix/service/children/configuration/main.omg) for layout.
The [process declaration adapter](../../../source/distribution/matrix/process/children/launch/declaration.omg) uses
[import policy](../../../source/distribution/matrix/service/children/launch/imports.omg) when it inspects an image.

### Policy adapter

[choose_work](../../../source/distribution/matrix/service/main.omg) selects a command given [facts and an event](../../../source/distribution/matrix/service/operations.omg).
[Progress](../../../source/distribution/matrix/service/progress.omg) selects the next step after completion.
[Request routing](../../../source/distribution/matrix/service/requests/main.omg) classifies authenticated callers.
The [comparison bridge](../../../source/distribution/matrix/bridge/policy/session.omg) adapts packet slots to this
interface. Older port records describe a Rust host that has since been retired.

The policy keeps loss queries separate from busy admissions, advances retained
reads before parking and distinguishes deferred events from dispatched events.
For the live control path follow [owner commands](../../../source/distribution/matrix/process/program/commands.omg)
and [child lifecycle](../../../source/distribution/matrix/process/children/lifecycle/spawn.omg).

# Matrix policy

For the running desktop start with the [process turn](../process/program/main.omg).
The [process](../process/README.md) holds live handles and enforces the order of
work. The [build plan](../native/build.omg) selects its entry.

This package also exposes individual decisions. Follow [child launch](children/launch/main.omg)
for admission and placement, [resource offers](children/launch/resources/main.omg)
for ceilings or [configuration](children/configuration/main.omg) for layout.
The [process declaration adapter](../process/children/declaration.omg) uses
[import policy](children/launch/imports.omg) when it inspects an image.

## Policy adapter

[choose_work](main.omg) selects a command given [facts and an event](operations.omg).
[Progress](progress.omg) selects the next step after completion.
[Request routing](requests/main.omg) classifies authenticated callers.
The [comparison bridge](../bridge/policy/session.omg) adapts packet slots to this
interface. Older port records describe a Rust host that has since been retired.

The policy keeps loss queries separate from busy admissions, advances retained
reads before parking and distinguishes deferred events from dispatched events.
For the live control path follow [owner commands](../process/program/commands.omg)
and [child lifecycle](../process/children/lifecycle.omg).

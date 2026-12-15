# Service boundaries

Find the message in the public contract, then open the receiving process.
The [Boot Matrix](../../distribution/matrix/boot/README.md) owns the stock
desktop connections and handles provider replacement.

| Operation | Shared vocabulary | Receiving code |
| --- | --- | --- |
| Present a scene | [Display](../contracts/display/display.omg) | [Compositor](display/process/compositor.omg) → [composition](display/README.md) |
| Deliver physical input | [Input](../contracts/input/input.omg) | [Input process](input/process/main.omg) → [Matrix connection](input/process/matrix.omg) |
| Read or update an object | [Storage](../contracts/storage/storage.omg) | [Server](storage/process/server.omg) → [dispatch](storage/process/dispatch.omg) |
| Play audio | [Audio](../contracts/audio/protocol.omg) | [Mixer](audio/process/server.omg) |
| Connect two lab endpoints | [Network](../contracts/network/channel.omg) | [Broker](network/service.omg) → [grants](network/grants.omg) |

For a native entry open its sibling `build.omg` to see the selected provider.
The [network lab](../../../tools/network-lab/README.md) supplies its own
compositions. A broker library alone does not start a service.

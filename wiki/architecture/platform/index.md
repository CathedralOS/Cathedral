# Platform

[Spec](../../spec/README.md) · [Source](../../../source/platform/) · [System layout](../repository_layout.md)

Follow a [protocol](protocols.md) to the [process runtime](runtime.md),
[Matrix hosting](hosting.md), [input and display](io.md) or [storage](storage.md).
For lower layers see [drivers](drivers.md), [firmware](firmware.md), [hardware paths](hardware.md) and
[shared libraries](utilities.md).

## Common platform

Start with the [service map](#service-boundaries) to trace a request from
its public protocol to the process that acts on it.

- [Contracts](../../../source/platform/contracts) define what the two parties agree on. A contract
  stays independent of either implementation.
- [Libraries](#platform-libraries) supply shared algorithms and clients.
  The [process runtime](runtime.md#omega-process-runtime) handles kernel
  calls, endpoints, pending replies and parking. [World](hosting.md#world)
  manages a Matrix's local grants and surfaces.
- [Drivers](../../../source/platform/drivers) adapt hardware. [Hardware facts](../../../source/platform/drivers/facts)
  describe formats without granting a device.

For provider selection and lifetime follow the [Boot Matrix](../distribution/session.md#boot-matrix).
A different distribution can choose different providers. The [hardware port
record](../../../TASKS_OMEGA_PORTS.md) distinguishes translated code from
exercised device paths.

## Service boundaries

[Source](../../../source/platform/services/)

Find the message in the public contract, then open the receiving process.
The [Boot Matrix](../distribution/session.md#boot-matrix) owns the stock
desktop connections and handles provider replacement.

| Operation | Shared vocabulary | Receiving code |
| --- | --- | --- |
| Present a scene | [Display](../../../source/platform/contracts/display/display.omg) | [Compositor](../../../source/platform/services/display/process/compositor.omg) → [composition](io.md#display-composition-service) |
| Deliver physical input | [Input](../../../source/platform/contracts/input/input.omg) | [Input process](../../../source/platform/services/input/process/main.omg) → [Matrix connection](../../../source/platform/services/input/process/matrix.omg) |
| Read or update an object | [Storage](../../../source/platform/contracts/storage/storage.omg) | [Server](../../../source/platform/services/storage/process/server.omg) → [dispatch](../../../source/platform/services/storage/process/dispatch.omg) |
| Play audio | [Audio](../../../source/platform/contracts/audio/protocol.omg) | [Mixer](../../../source/platform/services/audio/process/server.omg) |
| Connect two lab endpoints | [Network](../../../source/platform/contracts/network/channel.omg) | [Broker](../../../source/platform/services/network/service.omg) → [grants](../../../source/platform/services/network/grants.omg) |

For a native entry open its sibling `build.omg` to see the selected provider.
The [network lab](../../../tools/network-lab/README.md) supplies its own
compositions. A broker library alone does not start a service.

## Platform libraries

[Source](../../../source/platform/libraries/)

Choose by the state you are working with. [Services](#service-boundaries)
combine these libraries with process authority.

| Work | Entrances |
| --- | --- |
| Start a process or exchange requests | [Bootstrap](utilities.md#matrix-bootstrap-and-resource-offer-library), [runtime](runtime.md#omega-process-runtime), [coordination](utilities.md#cathedral-scoped-self-coordination-registry) |
| Allocate or share backing | [User heap](runtime.md#user-heap), [ordinary backing](runtime.md#cathedral-ordinary-backing) |
| Host a child view | [Matrix World](hosting.md#world), [app host boundary](hosting.md#native-app-requests) |
| Render or lay out content | [Drawing](../../../source/platform/libraries/render-commands), [bitmap font](utilities.md#bootstrap-bitmap-font), [layout](utilities.md#content-layout) |
| Send bytes | [Console streams](utilities.md#standardized-console-byte-streams-library), [network frames](../../../source/platform/libraries/network) |
| Persist objects | [Objects](storage.md#database-objects) → [engine](storage.md#pure-omega-copy-on-write-key-value-engine) → [volume](storage.md#storage-volume-envelope-and-byte-region-translation) → [blocks](storage.md#block-device-boundary) |
| Check content | [BLAKE3](utilities.md#blake3-cryptographic-hash) |
| Interpret firmware or machine data | [UEFI](../../../source/platform/libraries/uefi), [ACPI](../../../source/platform/libraries/acpi), [x86-64](../../../source/platform/libraries/x86_64) |
| Describe devices and interrupts | [PCI](../../../source/platform/libraries/pci), [VirtIO](../../../source/platform/libraries/virtio), [PIC](../../../source/platform/libraries/pic8259) |

The [driver](../../../source/platform/drivers) holds the hardware access granted to its process.
A library that decodes a register value needs no such grant.

## Ownership

Owns services/, drivers/ and libraries/ used across the OS independently of Cathedral desktop policy. Standard capture, input, audio and lifecycle contracts belong to this layer as they are implemented. It targets shared contracts and foundation, never kernel or distribution implementations. Folder placement does not itself provide runtime isolation.

See [the source layout](../repository_layout.md).

Update/install and loading services coordinate through explicit kernel authority;
component owners decide when and how their running instances adopt replacements.
Storage services own transaction/recovery orchestration, and authorized reporting
services assemble attestation from authentic observations. This does not make those
services untrusted by placement or invent cross-service atomicity. See
[installation and activation](../../spec/execution/updates.md).

## Library authority

[Source](../../../source/platform/libraries/)

**Scope.** Reusable Omega algorithms and adapters that are not independently
running services. The UEFI library contains pure helpers translated from the
pinned upstream under the licensed-port policy, alongside source/test provenance.

**Depends on.** Public contracts and lower-level foundation/library packages as
explicitly declared. No privileged-core internals or ambient hardware access.

**Authority.** Parsing or normalizing bytes produces data, never firmware,
physical-memory, port-I/O, or attestation authority. Any future authority-bearing
adapter must state its grants, boundaries, and lifetime separately.

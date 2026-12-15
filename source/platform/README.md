# Common platform

Start with the [service map](services/README.md) to trace a request from
its public protocol to the process that acts on it.

- [Contracts](contracts/) define what the two parties agree on. A contract
  stays independent of either implementation.
- [Libraries](libraries/README.md) supply shared algorithms and clients.
  The [process runtime](libraries/user-runtime/README.md) handles kernel
  calls, endpoints, pending replies and parking. [World](libraries/matrix/world/README.md)
  manages a Matrix's local grants and surfaces.
- [Drivers](drivers/) adapt hardware. [Hardware facts](drivers/facts/)
  describe formats without granting a device.

For provider selection and lifetime follow the [Boot Matrix](../distribution/matrix/boot/README.md).
A different distribution can choose different providers. The [hardware port
record](../../TASKS_OMEGA_PORTS.md) distinguishes translated code from
exercised device paths.

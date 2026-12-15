# Firmware handoff check

Use the [harness](../boot-harness-rs/README.md) with
`--canary-check` and `owned-machine-handoff-contract-canary`.
It runs the equivalent of the following command from the repository root.

```sh
omega --check --target uefi_x86_64 source/kernel/boot/uefi/build.omg
```

The check follows [the actual boot entry](../../source/kernel/boot/uefi/main.omg)
to the [firmware transaction](../../source/kernel/boot/uefi/firmware/ownership/ownership.omg).
The selected provider and the linear boot session belong to this executable.
For the physical handoff requirements see the [boot contract](../../wiki/spec/boot/uefi_boot_services.md).
Use the `smoke` workload to exercise the transition under QEMU.

# UEFI kernel runtime

The [boot build](../../../source/kernel/boot/uefi/build.omg) selects this package after firmware discovery.
[Memory setup](../../../source/kernel/boot/uefi/lab/memory/main.omg) supplies the retained state.
Start at the event that brought you here.

| Event | Follow |
| --- | --- |
| Install handlers | [Installation](../../../source/kernel/boot/uefi/lab/memory/install.omg) → [interrupt table and handlers](boot.md#bootstrap-interrupts) |
| Start a task bundle | [Timer loop](../../../source/kernel/boot/uefi/runtime/interrupts/timer.omg) → [execution](#running-a-task-bundle) |
| Serve a syscall | [Trap entry](../../../source/kernel/boot/uefi/runtime/interrupts/traps.omg) → [dispatch](../../../source/kernel/boot/uefi/runtime/syscalls/dispatch.omg) → [core decision](core.md#shared-kernel-mechanisms) |
| Perform a machine operation | [Device adapters](#kernel-device-adapters) → [CPU and board mechanisms](machines.md#machine-mechanisms) |

The build selects the same machine services for the whole runtime. These
directories describe responsibilities inside that package.

## Running a task bundle

[Bundle staging](../../../source/kernel/boot/uefi/lab/memory/bundle_stage.omg) uses the [parser](../../../source/kernel/boot/uefi/runtime/execution/bundle_v2.omg).
After [timer startup](../../../source/kernel/boot/uefi/runtime/interrupts/timer.omg), enter
[run_bundle_session](../../../source/kernel/boot/uefi/runtime/execution/session_loop.omg) with the [retained state](../../../source/kernel/boot/uefi/runtime/execution/runtime_state.omg).
Read the nested machines in execution order.

1. `start_session` and `enter_loop` prepare the session. `driver_loop`
   advances one turn at a time.
2. `run_one_turn` chooses boot, interrupt and deferred work. Follow
   [spawn](../../../source/kernel/boot/uefi/runtime/execution/session_spawn.omg) for child admission and [memory](../../../source/kernel/boot/uefi/runtime/execution/session_memory.omg)
   for changes to mapped pages.
3. `run_slot` handles [pending completions](../../../source/kernel/boot/uefi/runtime/execution/completion.omg) and moves
   [register state](../../../source/kernel/boot/uefi/runtime/execution/entry_state.omg) through the interrupt context.
4. `handle_syscall_if_any` calls [dispatch](../../../source/kernel/boot/uefi/runtime/syscalls/dispatch.omg).
   Follow a family there for its [user address checks](../../../source/kernel/boot/uefi/runtime/execution/address_space.omg)
   and [session policy](core.md#kernel-core-session-coordinator).

Immediate results return to the current slot. A blocked call leaves work
for a later turn. Both paths must preserve the caller's address space.

## Syscall dispatch

[The session loop](../../../source/kernel/boot/uefi/runtime/execution/session_loop.omg) passes the saved register
arguments to [dispatch_syscall](../../../source/kernel/boot/uefi/runtime/syscalls/dispatch.omg). [Core trap policy](../../../source/kernel/core/session/traps.omg)
classifies the number. Each family handles its own user buffers and calls
the corresponding session operation. Memory operations need no extra adapter.

Follow [IPC](../../../source/kernel/boot/uefi/runtime/syscalls/ipc.omg) for message and wait buffers, [tasks](../../../source/kernel/boot/uefi/runtime/syscalls/tasks.omg) for
spawn records, or [devices](../../../source/kernel/boot/uefi/runtime/syscalls/devices.omg) for hardware requests. The shared
[result](../../../source/kernel/boot/uefi/runtime/syscalls/result.omg) distinguishes immediate register writes from blocked or
exiting tasks. [Completions](../../../source/kernel/boot/uefi/runtime/execution/completion.omg) deliver deferred
results when a task runs again.

## Kernel device adapters

Start at [device syscall handling](../../../source/kernel/boot/uefi/runtime/syscalls/devices.omg) for requests
from a task. [Core policy](../../../source/kernel/core/session/memory_devices.omg)
checks task rights. [Hardware I/O](../../../source/kernel/boot/uefi/runtime/devices/hw_io.omg) performs the machine operations.

- [PCI configuration](../../../source/kernel/boot/uefi/runtime/devices/pci/pci_config.omg) and [interrupt mode](../../../source/kernel/boot/uefi/runtime/devices/pci/pci_interrupt_mode.omg)
  support device setup. [Root bus discovery](../../../source/kernel/boot/uefi/runtime/devices/pci/root_bus.omg)
  reads bus zero for [EDU](../../../source/kernel/boot/uefi/runtime/devices/edu/edu_discovery.omg) and AC'97.
  It probes all seven additional functions when function zero advertises multifunction.
  These single-instance drivers require a unique vendor and product match. The driver
  validates its own BARs before enabling the selected function. Bridge traversal and
  hotplug are outside this boot scan.
- [VirtIO input](../../../source/kernel/boot/uefi/runtime/devices/virtio_input.omg), [queue pairs](../../../source/kernel/boot/uefi/runtime/devices/queue_pair.omg) and
  [AC'97](../../../source/kernel/boot/uefi/runtime/devices/ac97_hw.omg) own device-specific state.
- [Firmware snapshot](../../../source/kernel/boot/uefi/runtime/devices/firmware_snapshot.omg) exposes copied table data.
  [Serial](../../../source/kernel/boot/uefi/runtime/devices/serial.omg) also serves kernel diagnostics.

See the [runtime](#uefi-kernel-runtime) for how interrupts and task execution meet.

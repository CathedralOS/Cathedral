# Hardware code paths

[Platform guide](index.md) · [Firmware compatibility](../../spec/boot/firmware_compatibility.md) · [Port evidence](../../history/hardware/index.md)

Start with the caller. [Firmware boot](../kernel/boot.md) holds the firmware
session. The [ACPI driver](firmware.md) consumes a copied table. A decoder
receives data and has no implicit right to touch hardware.

## ACPI

| Starting question | Entry and next decision |
| --- | --- |
| Is this a valid table? | [Parser](../../../source/platform/libraries/acpi/tables/parser.omg) checks the header and root. Follow [topology](../../../source/platform/libraries/acpi/tables/topology/) for controller data or [fixed tables](../../../source/platform/libraries/acpi/tables/fixed/) for FADT and lock data. |
| How is a namespace built? | [Program preparation](../../../source/platform/libraries/acpi/pipeline/program.omg) selects [tables](../../../source/platform/libraries/acpi/pipeline/tables/) and drives the [AML loader](../../../source/platform/libraries/acpi/aml/loader.omg). It reads [declarations](../../../source/platform/libraries/acpi/aml/declarations/) into the [namespace](../../../source/platform/libraries/acpi/aml/namespace/). |
| What does a method do? | [Named evaluation](../../../source/platform/libraries/acpi/pipeline/evaluation.omg) enters [the engine](../../../source/platform/libraries/acpi/interpreter/execution/engine.omg). Follow [decode](../../../source/platform/libraries/acpi/interpreter/execution/decode_execution.omg) to [operands](../../../source/platform/libraries/acpi/interpreter/execution/operands/), [operators](../../../source/platform/libraries/acpi/interpreter/execution/operators/) and [targets](../../../source/platform/libraries/acpi/interpreter/execution/targets/). [Retirement](../../../source/platform/libraries/acpi/interpreter/execution/frames/retire.omg) completes a step. |
| Where does a field require outside work? | [Field layout](../../../source/platform/libraries/acpi/aml/field_layout/) describes the field. [Field requests](../../../source/platform/libraries/acpi/interpreter/execution/fields/field_request.omg) leave execution for the [pipeline](../../../source/platform/libraries/acpi/pipeline/fields/). The older [field syntax package](../../../source/platform/libraries/acpi/aml/fields/) imports the AML package. |

See [method examples](../../../tools/acpi-method-canary/README.md) and
[resource vectors](../../../tools/acpi-resource-canary/README.md) for checks.

## Other starting points

- [UEFI contracts](../../../source/contracts/uefi/raw/) describe the raw layouts.
  Follow [table helpers](../../../source/platform/libraries/uefi/tables/),
  [paths](../../../source/platform/libraries/uefi/paths/) or
  [service formats](../../../source/platform/libraries/uefi/services/) for decoded values.
- [x86-64 translation](../../../source/platform/libraries/x86_64/paging/translation.omg)
  interprets captured entries. [Mapping plans](../../../source/platform/libraries/x86_64/mapping/)
  describe updates. The [architecture owner](../kernel/machines.md) performs privileged operations.
- [VirtIO](../../../source/platform/libraries/virtio/) separates transport,
  queues and device-specific formats. Follow the [network driver](../../../source/platform/drivers/virtio-net/driver.omg)
  into the [kernel adapters](../kernel/runtime.md#kernel-device-adapters) for a live exchange.
- [Register facts](../../../source/platform/drivers/facts/) cover descriptor,
  interrupt, page and board layouts. [Driver ownership](drivers.md) describes
  the boundary between describing a register and granting access to it.

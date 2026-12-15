# Hardware translation records

These are provenance records and verification snapshots. Historical commands,
hashes and paths in captured data refer to the revision tested. The inventory
JSON and vectors retain their original bytes. Use the [current hardware
guide](../../architecture/platform/hardware.md) for live code and the
[specification](../../spec/README.md) for contracts.

| Subject | Records |
| --- | --- |
| UEFI | [Declarations](uefi-contracts/PORT.md), [ABI comparisons](uefi-contracts/raw/CONFORMANCE.md) and [library translations](uefi/) |
| ACPI | [Scope and upstream inventory](acpi/PORT.md), [AML](acpi/aml/PORT.md), [execution](acpi/interpreter/execution/PORT.md), [pipeline](acpi/pipeline/PORT.md) |
| x86-64 | [Module correspondence](x86_64/MODULES.md), [translation status](x86_64/PORT.md) and [reconciliation](x86_64/RECONCILIATION.md) |
| Device formats | [Register facts](drivers/facts/), [PCI](pci/), [VirtIO](virtio/), [PIC](pic8259/) and [drivers](drivers/) |

Keep the [license notices](../../../THIRD_PARTY_NOTICES.md), upstream pin and
[source review](../../architecture/prior_art_and_hardware_facts.md) together
when updating a translation. Files named for a single operation have their
matching inventory or vectors in the same subject directory.

# Platform libraries

Choose by the state you are working with. [Services](../services/README.md)
combine these libraries with process authority.

| Work | Entrances |
| --- | --- |
| Start a process or exchange requests | [Bootstrap](bootstrap/README.md), [runtime](user-runtime/README.md), [coordination](coordination/README.md) |
| Allocate or share backing | [User heap](user-heap/README.md), [ordinary backing](ordinary-backing/README.md) |
| Host a child view | [Matrix World](matrix/world/README.md), [app host boundary](app-host/README.md) |
| Render or lay out content | [Drawing](render-commands/), [bitmap font](bitmap-font/README.md), [layout](content-layout/README.md) |
| Send bytes | [Console streams](console-streams/README.md), [network frames](network/) |
| Persist objects | [Objects](database-objects/README.md) → [engine](storage-engine/README.md) → [volume](storage-volume/README.md) → [blocks](block-device/README.md) |
| Check content | [BLAKE3](blake3/README.md) |
| Interpret firmware or machine data | [UEFI](uefi/), [ACPI](acpi/), [x86-64](x86_64/) |
| Describe devices and interrupts | [PCI](pci/), [VirtIO](virtio/), [PIC](pic8259/) |

The [driver](../drivers/) holds the hardware access granted to its process.
A library that decodes a register value needs no such grant.

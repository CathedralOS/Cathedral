# QEMU EDU register qualification

The board decodes the enumerated EDU BAR0 and restricts the lab to 32-bit
identification, liveness and interrupt registers. The native canary checks
every byte offset on the first page in both directions. It also rejects a
truncated aperture, an unassigned BAR, an I/O BAR, an unexpected memory BAR
type, oversized offsets and partial transfers.

```sh
omega --target linux_x86_64 --build-dir build/edu-register-canary tools/edu-register-canary/build.omg
build/edu-register-canary/omega-program
```

## Device observations

On QEMU 10.0.13, q35 with OVMF assigned a 1 MiB memory BAR at
`0x80000000` when EDU was the only add-in device. Identification returned
`0x010000ed`. With memory decoding enabled and bus mastering disabled,
writing `0x13579bdf` to liveness returned `0xeca86420` on readback.
Raising bits 0 and 1 separately and acknowledging them separately produced
status values 0, 1, 3, 2 and 0. The IOAPIC input stayed asserted until both
bits cleared.

| EDU BDF | PCI interrupt pin | PCI interrupt line | Observed IOAPIC input |
| --- | ---: | ---: | ---: |
| 00:01.0 | 1 | 255 | 21 |
| 00:02.0 | 1 | 255 | 22 |
| 00:03.0 | 1 | 255 | 23 |

These observations came from QEMU's device model before running Cathedral.
PCI interrupt line 255 supplies no usable route. Guest integration needs the
platform's PCI interrupt routing information for the enumerated function.

### Reproduce the first row

Start the emulator with local QMP and qtest sockets. `OVMF` is a combined x86-64 OVMF image.

```sh
run=$(mktemp -d)
qemu-system-x86_64 -machine q35,accel=tcg -nodefaults -m 128M -display none \
    -serial none -monitor none -bios "$OVMF" -device edu,id=cathedral-edu,addr=01.0 \
    -qmp "unix:$run/qmp,server=on,wait=off" -qtest "unix:$run/test,server=on,wait=off" \
    -qtest-log /dev/null &
```

Connect to the QMP socket with `socat - UNIX-CONNECT:"$run/qmp"`. Issue
`{"execute":"qmp_capabilities"}` followed by `{"execute":"query-pci"}`.
After firmware has assigned the memory BAR, issue `{"execute":"stop"}`.
In another terminal, connect to the test socket. Use its actual path and
the addresses from this run. The following qtest commands apply to the BDF and
BAR in the first row. For this isolated EDU fixture enable only memory decode
in the device's PCI command word.

```text
outl 0xcf8 0x80000800
inl 0xcfc
outl 0xcf8 0x80000804
outw 0xcfc 0x2
inw 0xcfc
irq_intercept_in ioapic
readl 0x80000000
writel 0x80000004 0x13579bdf
readl 0x80000004
readl 0x80000024
writel 0x80000060 1
readl 0x80000024
writel 0x80000060 2
readl 0x80000024
writel 0x80000064 1
readl 0x80000024
writel 0x80000064 2
readl 0x80000024
```

QMP `{"execute":"quit"}` closes the emulator. Repeat with slots 02 and 03,
using their corresponding configuration addresses. Register semantics are
defined by the [QEMU EDU specification](https://www.qemu.org/docs/master/specs/edu.html).

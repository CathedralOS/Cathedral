# QEMU USB keyboard replay

[Tools](../../index.md) · [Decoder](../../../../source/platform/drivers/usb-hid/) · [Replay](../../../../tools/checks/devices/usb-keyboard/)

The check sends physical events from a recorded QEMU USB keyboard through
the [Notes input path](../../../../source/distribution/applications/notes/app/session/input.omg).
The capture uses a dedicated QEMU xHCI controller with OVMF driving it.
Cathedral runs the decoder and editor on the host. The live desktop still
uses the PS/2 keyboard. The replay has no live input or storage grant.

## Capture a synthetic sequence

Run in a new scratch directory on Linux with QEMU 10 and a combined
OVMF image. The commands below create a writable copy of the firmware.
Use only the test keys. USB captures can include every keystroke.

```sh
cp "$OVMF" ovmf.fd
"$QEMU" -machine q35 -m 256 -display none -monitor stdio -serial file:serial.log \
  -nic none -drive if=pflash,format=raw,file=ovmf.fd \
  -device qemu-xhci,id=xhci -device usb-kbd,bus=xhci.0,pcap=keyboard.pcap
```

Wait for the firmware shell prompt in `serial.log`. Enter these monitor
commands one at a time, letting each key release before the next command.
Space establishes a released state even on devices that omitted an
initial all-up report.

```text
sendkey spc 120
sendkey h 120
sendkey i 120
sendkey backspace 120
sendkey e 120
quit
```

## Check the capture

From the repository root set `CAPTURE` to the recorded file's path.

```sh
omega build --compare-tests --build-dir build/checks/usb-hid source/platform/drivers/usb-hid/build.omg
omega build --target linux_x86_64 --build-dir build/checks/hid-replay tools/checks/devices/usb-keyboard/build.omg
build/checks/hid-replay/cathedral_usb_keyboard < "$CAPTURE"
```

The fixture reader accepts up to 64 KiB of little-endian QEMU USB PCAP
(link type 220). It binds interrupt completions to the device address
and endpoint in the captured configuration. The test expects H and I,
Backspace and E with releases. It checks the final draft `he`, caret
position 2, four edits and no saved bytes. An incomplete file or unexpected
sequence must return 1. For a negative check, feed the first 400 bytes.

The descriptor check deliberately covers one USB 2.0 boot keyboard on
interface zero with a single eight-byte interrupt IN endpoint. The fixture
assumes the QEMU reports use the boot layout. A live driver must admit
the device separately and establish boot protocol before relying on that
layout. The check exercises neither xHCI ring ownership nor seat admission.

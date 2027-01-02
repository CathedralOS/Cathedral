# QEMU USB keyboard

[Tools](../../index.md) · [Decoder](../../../../source/platform/drivers/usb-hid/) · [Replay](../../../../tools/checks/devices/usb-keyboard/)

The replay and live controller checks send QEMU USB keyboard events through
the [Notes input path](../../../../source/distribution/applications/notes/app/session/input.omg).
The capture uses a dedicated QEMU xHCI controller with OVMF driving it.
Cathedral runs the decoder and editor on the host. The live desktop still
uses the PS/2 keyboard. The replay has no live input or storage grant.

## Drive the controller directly

Use a fresh, isolated QEMU 10 process on Linux. The [driver fixture](../../../../tools/checks/devices/usb-keyboard/controller.omg)
owns this VM's PCI setup and nine pages starting at 1 MiB. The test ROM
halts the emulated CPU. No OS or firmware runs alongside the controller
owner. Never attach this test bus to a running desktop or a VM with real
devices, data or credentials.

In a first terminal, from the Cathedral root, run

```sh
omega build --target linux_x86_64 --build-dir build/host/xhci tools/checks/devices/usb-keyboard/build.omg
check="$PWD/build/host/xhci/cathedral_usb_keyboard"
run="$(mktemp -d)"
echo "$run"
"$check" -r >"$run/idle.bin"
mkfifo "$run/test.in" "$run/test.out"
"$QEMU" -machine q35 -m 64 -nodefaults -display none -nic none \
  -device qemu-xhci,id=xhci,addr=04.0 -device usb-kbd,id=kbd,bus=xhci.0 \
  -bios "$run/idle.bin" -monitor stdio -qtest "pipe:$run/test" \
  -qtest-log /dev/null -trace 'usb_xhci_queue_event'
```

In another terminal at the Cathedral root, set `run` to the printed
directory and start the controller. Standard input and output carry the
[qtest protocol](../../../../tools/checks/devices/usb-keyboard/qtest.omg).
Diagnostics go to standard error.

```sh
build/host/xhci/cathedral_usb_keyboard -q <"$run/test.out" >"$run/test.in"
```

At the ready message, enter the following commands in the QEMU monitor.
Wait for each release before sending the next key. The driver bounds the
polls for each completion. Start with a fresh VM if the check times out.

```text
sendkey spc 80
sendkey h 80
sendkey i 80
sendkey backspace 80
sendkey e 80
```

Expect ten successful interrupt IN completions with a wrap from event
index 15 to index 0. The first release synchronizes the keyboard.
The test requires `he` in Notes, four edits and no saved bytes, then
halts the controller and disables bus mastering. Quit QEMU with `quit`
after the result. Replacing `usb-kbd` with `usb-mouse` must fail before
polling for keys. Ending with T instead of E must fail the input check.

This fixture selects a specific QEMU layout, one high-speed device on
port 5, configuration 1, interface 0, endpoint 0x81 and boot protocol.
It submits one descriptor at a time and checks the exact pointer, slot,
endpoint, residual size and completion code before reading a buffer.
The [event cursor](../../../../source/platform/drivers/xhci/events.omg)
runs with no device access. Check its invalid and stale cases with
`omega build --compare-tests source/platform/drivers/xhci/build.omg`.
A future in-kernel adapter needs its own admitted register ranges,
DMA ownership and seat routing.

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
layout. This file replay alone exercises neither xHCI ring ownership nor seat admission.

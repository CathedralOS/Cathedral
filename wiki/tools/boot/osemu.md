# Replaying the kernel smoke in OsEmu

[Boot harness](harness.md) · [OsEmu firmware notes](https://github.com/CathedralOS/OsEmu/blob/288e4c659c97a7d0895bedf4786a9618effb089e/docs/cathedral.md)

Use the EFI executable produced by a passing QEMU smoke. This checks the
same kernel with synthetic EFI services and with OVMF from reset. It also
checks whether restoring the same machine state twice gives identical
guest output and exit counts. This is a kernel test. It does not launch
the desktop or exercise physical devices.

Use sibling checkouts of Cathedral, OsEmu `288e4c659c97a7d0895bedf4786a9618effb089e`
and Silicon `b6e3eada50825f99018b6ab956cfe0deeecf7fb0`. The reference run used
the Cathedral kernel from `a7d6a7dd` built with Rust-hosted Omega
`bfa4d2df61f2ac8094a5033ed0abb187163df869` on Linux x86-64 and existing
OsEmu tools from the revisions above. Set `OMEGA_BIN`, `OMEGA_LIBRARY_ROOT` and `LLVM_BIN` to the
compiler, matching library and LLVM binary directory. Set `QEMU` to the
x86-64 QEMU executable and `OVMF` to the firmware path used by the harness.
Start in Cathedral with the [harness built](harness.md).

Use the staged boot file from the smoke directory. Running another mode
can replace the kernel builder's shared output. The staged file stays
with the serial log for that smoke run until you run smoke again. Skip
the four OsEmu builds if you already have those tool revisions.

```sh
set -eu
build/host/harness/cathedral_harness --boot "$PWD" "$OMEGA_BIN" linux_x86_64 smoke 240000 256 "$QEMU" "$OVMF" "$OMEGA_LIBRARY_ROOT" "$LLVM_BIN"
smoke="$PWD/build/boot-harness-rs/smoke"
efi="$smoke/esp/EFI/BOOT/BOOTX64.EFI"
cd ../OsEmu
"$OMEGA_BIN" build --build-dir build/check tools/boot-check/build.omg
"$OMEGA_BIN" build --build-dir build/efi apps/efi/build.omg
"$OMEGA_BIN" build --build-dir build/esp tools/esp/build.omg
"$OMEGA_BIN" build --build-dir build/reset apps/reset/build.omg
sed -n '/Hello from Omega/,$p' "$smoke/serial.log" > build/qemu.serial
build/check/boot_check --full < build/qemu.serial
build/efi/osemu_efi < "$efi" > build/direct.serial 2> build/direct.log
grep 'kernel exit 0x10 ' build/direct.log
build/check/boot_check --full < build/direct.serial
```

Use a matched pair of 4 MiB layout images. The reference SHA-256 digests
for CODE and the clean VARS template were
`624e06de18b4fa535e90db7160d00d3d07d206422b89999bf1e27d920264e4e0` and
`5d2ac383371b408398accee7ec27c8c09ea5b74a0de0ceea6513388b15be5d1e`.
Keep the raw firmware output. Pass only the kernel portion to the checker.

```sh
code=/usr/share/OVMF/OVMF_CODE_4M.fd
vars=/usr/share/OVMF/OVMF_VARS_4M.fd
build/esp/osemu_esp < "$efi" > build/kernel.raw
build/reset/osemu_reset --ram=256 --steps=3000000000 "$vars" "$PWD/build/kernel.raw" < "$code" > build/cold.serial 2> build/cold.log
grep 'debug exit 0x10 ' build/cold.log
sed -n '/^Hello from Omega/,$p' build/cold.serial > build/kernel.serial
build/check/boot_check --full < build/kernel.serial
```

The reference checkpoint was after the greeting and before the owned
memory report. Its position depends on both firmware and kernel. If they
change, choose a step between complete guest lines before kernel exit.
During save, stdout holds the binary checkpoint and stderr includes both
the guest prefix and the checkpoint diagnostic.

```sh
build/reset/osemu_reset --ram=256 --save-at=680000000 "$vars" "$PWD/build/kernel.raw" < "$code" > build/guest.osfc 2> build/save.log
build/reset/osemu_reset --ram=256 --load --steps=200000000 < build/guest.osfc > build/resume.serial 2> build/resume.log
build/reset/osemu_reset --ram=256 --load --steps=200000000 < build/guest.osfc > build/repeat.serial 2> build/repeat.log
grep 'debug exit 0x10 ' build/resume.log
cmp build/resume.serial build/repeat.serial
cmp build/resume.log build/repeat.log
sed -n '/^Hello from Omega/,/^OSFC checkpoint/{ /^OSFC checkpoint/!p; }' build/save.log > build/joined.serial
cat build/resume.serial >> build/joined.serial
cmp build/kernel.serial build/joined.serial
build/check/boot_check --full < build/joined.serial
```

All four checker runs should report `PASS full 27/27 through Ring-3 fault ok`.
The reference cold run and both restores exited at step `0x2d470529`.

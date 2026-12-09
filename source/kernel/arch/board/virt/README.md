# QEMU virt board

Fixed QEMU `virt` board parameters and register policies mirrored from
`source-rs/kernel/arch/board/virt/`:

- [virt.omg](virt.omg): physical RAM and MMIO identity windows
  (`[0, 0x4000_0000)` Device-nGnRnE, `[0x4000_0000, 0x8000_0000)` Normal RAM),
  PL011 UART transmit-ready predicate, GICv2 distributor/CPU interface register
  offsets and timer PPI 27 routing/acknowledgement helpers, and QEMU
  semihosting `SYS_EXIT_EXTENDED` exit block encoding.

No PC transports (`keyboard`, `disk`, `vmmouse`, or `COM2`) exist on this board.
Descriptor encoding and MMIO activation remain with the AArch64 ISA owner.

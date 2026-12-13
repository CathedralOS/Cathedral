/* CTHIMG01 x86-64. LLD writes a flat file. The header page and the two
   resource slots exist only on disk. No ELF program headers are emitted. */
ENTRY(_start)
SECTIONS {
    . = 0x7ffffff000;
    .header : {
        QUAD(0x3130474d49485443)
        QUAD(1)
        QUAD(1)
        QUAD(ADDR(.resources) + SIZEOF(.resources) - ADDR(.header))
        QUAD(_start)
        QUAD(stack_pages)
        QUAD(SIZEOF(.text))
        QUAD(SIZEOF(.rodata))
    }
    . = 0x8000000000;
    .text : { KEEP(*(.text._start)) *(.text .text.*) }
    . = ALIGN(4096);
    .rodata : { KEEP(*(.cathedral.imports)) *(.rodata .rodata.*) }
    .resources : { QUAD(0) . += 56; }
    .symtab : { *(.symtab) }
    .shstrtab : { *(.shstrtab) }
    .strtab : { *(.strtab) }
    /DISCARD/ : { *(.eh_frame*) *(.comment) *(.note*) }
    ASSERT(ADDR(.text) == 0x8000000000, "unexpected code alignment")
    ASSERT(ADDR(.rodata) == ALIGN(ADDR(.text) + SIZEOF(.text), 4096), "unexpected data alignment")
    ASSERT(SIZEOF(.rodata) >= 144, "missing process imports")
    ASSERT(ADDR(.resources) - ADDR(.text) <= 496 * 4096, "image exceeds the x86-64 profile")
}

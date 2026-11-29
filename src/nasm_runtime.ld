OUTPUT_FORMAT(elf32-i386)
ENTRY(entries)
PHDRS { code PT_LOAD FLAGS(5); data PT_LOAD FLAGS(6); }
SECTIONS {
 . = 0x20000;
 .entry : { KEEP(*(.entry)) } :code
 .text : { *(.text*) } :code
 .rodata : { *(.rodata*) } :code
 . = ALIGN(32);
 .data : { *(.data*) } :data

 ASSERT(. < 0x30000, "C runtime invades kernel scratch")
 .runtime_state 0x6e000 (NOLOAD) : { *(.bss*) *(COMMON) } :data
 ASSERT(. <= 0x70000, "C runtime state exceeds reserved 8 KiB")
 /DISCARD/ : { *(.comment) *(.note*) *(.eh_frame*) }
}

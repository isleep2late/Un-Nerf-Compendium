ENTRY(PG_ClearTempFieldEventData)

INCLUDE syms.ld

SECTIONS
{
    .pgcave 0x08E40000 :
    {
        *(.text .text.*)
        *(.glue_7 .glue_7t .vfp11_veneer .v4_bx)
        *(.rodata .rodata.*)
        *(.data .data.*)
        *(.pgscripts)
    }
    .hook_cleartemp 0x0809D344 : { *(.hook_cleartemp) }
    .hook_eon 0x0813B514 : { *(.hook_eon) }
    .hook_mirage 0x0813793C : { *(.hook_mirage) }
    .hook_mgman 0x08276B03 : { *(.hook_mgman) }
    .hook_steven 0x0822DC7B : { *(.hook_steven) }
    .bss (NOLOAD) : { *(.bss .bss.* COMMON) }
    /DISCARD/ : { *(.ARM.exidx*) *(.ARM.extab*) *(.ARM.attributes) *(.comment) *(.note*) }
}

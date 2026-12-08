SECTIONS { . = 0x0217c660; .text : { *(.text.is2l_find) *(.text*) *(.rodata*) } /DISCARD/ : { *(.ARM.*) *(.comment) *(.data*) *(.bss*) } }

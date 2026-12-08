SECTIONS { . = HOOK_AT; .text : { *(.text.is2l_find) *(.text*) *(.rodata*) } /DISCARD/ : { *(.ARM.*) *(.comment) *(.data*) *(.bss*) } }

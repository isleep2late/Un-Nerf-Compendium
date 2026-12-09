.arm
.syntax unified
sel:
    ldr   r0, [r8, #0x18]
    ldr   r0, [r0, #8]
    mov   r5, #0
    cmp   r0, #4
    moveq r5, #0x78
    cmp   r0, #3
    moveq r5, #0xf0
    cmp   r0, #2
    moveq r5, #0x168
    ldr   r0, lit_table
    add   r5, r5, r0
    b     done
lit_table: .word 0
    nop
    nop
    nop
    nop
    nop
    nop
    nop
done:

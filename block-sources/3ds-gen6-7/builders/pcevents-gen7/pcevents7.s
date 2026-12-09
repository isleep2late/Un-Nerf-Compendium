.arm
.syntax unified
.global pce_hook
pce_hook:
    ldr   r12, lit_caller
    cmp   lr, r12
    bne   pce_out
    push  {r0-r7, lr}
    mov   r4, r0
    add   r5, r4, #0x104
    mov   r6, #0
    mov   r7, #0
    mov   r1, #0
1:  ldrh  r2, [r5, #2]
    cmp   r2, #0
    bne   2f
    cmp   r6, #0
    moveq r6, r5
    b     3f
2:  ldrb  r2, [r5, #0x52]
    tst   r2, #2
    beq   4f
    cmp   r7, #0
    moveq r7, r5
    b     3f
4:  ldrb  r2, [r5, #0x51]
    cmp   r2, #0
    beq   pce_done
3:  add   r5, r5, #0x108
    add   r1, r1, #1
    cmp   r1, #0x30
    blo   1b
    cmp   r6, #0
    moveq r6, r7
    cmp   r6, #0
    beq   pce_done
    svc   0x28
    ldr   r2, lit_count
    ldr   r3, lit_table
    lsl   r0, r0, #16
    lsr   r0, r0, #16
    mul   r0, r2, r0
    lsr   r0, r0, #16
    mov   r1, #0
5:  add   r12, r0, #0x700
    add   r7, r4, #4
    ldrb  r5, [r7, r12, lsr #3]!
    and   r12, r12, #7
    mov   lr, #1
    lsl   lr, lr, r12
    tst   r5, lr
    beq   6f
    add   r0, r0, #1
    cmp   r0, r2
    movhs r0, #0
    add   r1, r1, #1
    cmp   r1, r2
    blo   5b
    b     pce_done
6:  orr   r5, r5, lr
    strb  r5, [r7]
    add   r0, r0, r0, lsl #5
    add   r3, r3, r0, lsl #3
    mov   r1, #0x108
7:  ldr   r5, [r3], #4
    str   r5, [r6], #4
    subs  r1, r1, #4
    bne   7b
pce_done:
    pop   {r0-r7, lr}
pce_out:
    .word 0xE7F000F0
    .word 0xE7F000F1
lit_caller: .word 0
lit_count:  .word 0
lit_table:  .word 0

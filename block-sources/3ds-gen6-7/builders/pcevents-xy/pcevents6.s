.arm
.text
.global _start
_start:
    push {r0-r8, lr}
    ldr r1, [lr, #-16]
    ldr r2, lit_sig1
    cmp r1, r2
    ldreq r1, [lr, #-12]
    ldreq r2, lit_sig2
    cmpeq r1, r2
    bne out
    mov r4, r0
    add r5, r4, #0x104
    mov r6, #0
scan:
    ldrh r1, [r5, #2]
    cmp r1, #0
    beq pick
    ldrb r1, [r5, #0x52]
    tst r1, #2
    beq out
    add r6, r6, #1
    cmp r6, #24
    addlo r5, r5, #0x108
    blo scan
pick:
    ldr r7, lit_table
    ldr r8, [r7]
    cmp r8, #0
    beq out
    mov r0, r8
    ldr r1, lit_rand
    blx r1
    cmp r0, r8
    movhs r0, #0
    mov r6, r0
    mov r3, r8
probe:
    add r1, r7, #4
    add r1, r1, r6, lsl #1
    ldrh r1, [r1]
    add r2, r4, #4
    ldrb r12, [r2, r1, lsr #3]
    and r0, r1, #7
    mov lr, #1
    mov lr, lr, lsl r0
    tst r12, lr
    beq found
    add r6, r6, #1
    cmp r6, r8
    movhs r6, #0
    subs r3, r3, #1
    bne probe
    b out
found:
    orr r12, r12, lr
    strb r12, [r2, r1, lsr #3]
    add r1, r8, r8
    add r1, r1, #3
    bic r1, r1, #3
    add r1, r1, #4
    add r1, r7, r1
    mov r2, #0x108
    mul r0, r6, r2
    add r1, r1, r0
    ldrh r0, [r1]
    add r3, r4, #4
    ldrb r12, [r3, r0, lsr #3]
    and r0, r0, #7
    mov lr, #1
    orr r12, r12, lr, lsl r0
    ldrh r0, [r1]
    strb r12, [r3, r0, lsr #3]
    mov r0, r5
    ldr r3, lit_memcpy
    blx r3
out:
    pop {r0-r8, lr}
    mov r2, r0
    ldr pc, lit_ret
lit_sig1: .word 0xE2806B65
lit_sig2: .word 0xE2866058
lit_table: .word 0
lit_rand: .word 0
lit_memcpy: .word 0
lit_ret: .word 0

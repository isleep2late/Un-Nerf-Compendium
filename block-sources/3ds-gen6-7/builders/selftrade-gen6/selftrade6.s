    .arm
    .text
    .global c1
    .global c2
    .global c3
c1:
    tst r5, #0x100
    ldreq r0, [r8]
    beq H1RET
    b SWAP
c2:
    movs r4, r0
    push {r0-r3, r12, lr}
    bl selfcopy
    pop {r0-r3, r12, lr}
    cmp r4, #0
    bx lr
c3:
    push {r0-r3, r12, lr}
    bl selfcopy
    pop {r0-r3, r12, lr}
    mov r0, r4
    bx lr
selfcopy:
    tst r5, #0x100
    bxeq lr
    cmp r4, #0
    bxeq lr
    push {r4, r5, r6, lr}
    sub sp, sp, #0xe8
    ldr r0, [r4, #0xc]
    mov r1, sp
    ldr r12, =SER
    blx r12
    ldr r0, [r9]
    ldr r12, [r0]
    mov r0, r9
    mov r1, sp
    blx r12
    ldr r2, [r8]
    add r2, r2, #ZA
    add r2, r2, #ZB
    ldr r3, [r8]
    add r3, r3, #RA
    add r3, r3, #RB
    mov r1, r4
    mov r0, r9
    ldr r12, =EVO
    blx r12
    add sp, sp, #0xe8
    pop {r4, r5, r6, pc}
    .ltorg

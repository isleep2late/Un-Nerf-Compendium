    .arm
    .text
    .global caveA
    .global caveC
caveA:
    push {r1, lr}
    ldr r1, [r4, #0xc]
    tst r1, #0x80
    ldrne r1, [r4, #4]
    orrne r1, r1, #0x100
    strne r1, [r4, #4]
    ldr r4, [r4, #0xc]
    and r4, r4, #0x7f
    pop {r1, pc}
caveC:
    push {r1, r2, r3, r5, r6, r7, r8, lr}
    ldr r0, [r4, #TRAY]
    tst r0, #0x100
    beq 9f
    bic r0, r0, #0x100
    str r0, [r4, #TRAY]
    mov r5, r0
    bl GM
    ldr r0, [r0, #0x24]
    cmp r5, #0xff
    beq 1f
    ldr r0, [r0, #4]
    add r0, r0, #0x3c00
    add r0, r0, #0x30c
    add r1, r4, #RECV
    mov r2, r5
    ldr r3, [r4, #POS]
    bl BOXLOAD
    b 8f
1:
    ldr r0, [r0, #0xc]
    ldr r1, [r4, #POS]
    bl GETMEMBER
    mov r1, r0
    add r0, r4, #RECV
    bl COPYFROM
8:
    ldr r0, [r4, #TRAY]
9:
    pop {r1, r2, r3, r5, r6, r7, r8, pc}

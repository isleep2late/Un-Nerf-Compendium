    .arm
    .text
    .global cosmog_keep
cosmog_keep:
    push {r4, r5, r6, lr}
    mov r4, r0
    mov r5, r1
    bl MONS
    ldr r1, =UB_A
    cmp r0, r1
    ldrne r1, =UB_B
    cmpne r0, r1
    beq other
    ldr r1, =COSMOG
    cmp r0, r1
    bne pass
    bl GAME_MANAGER
    ldr r0, [r0, #0x24]
    ldr r1, =SECOND_FLAG
    ldr r0, [r0, #4]
    add r0, r0, #0x1000
    add r0, r0, #0x590
    bl CHECK_FLAG
    cmp r0, #0
    beq pass
    mov r0, r4
    ldr r1, =OTHER_PLACE
    mov r2, #1
    bl SET_PLACE
other:
    mov r0, r4
    ldr r1, =OTHER
    pop {r4, r5, r6, lr}
    b SETV
pass:
    mov r0, r4
    mov r1, r5
    pop {r4, r5, r6, lr}
    b CHAIN
    .ltorg

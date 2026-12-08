.arm
.global _start
_start:
caveA:
    push {r4, lr}
    mov r4, r0
    bl TAIL
    mov r0, r4
    bl mark
    pop {r4, pc}
caveB:
    add sp, sp, #8
    mov r0, r8
    bl mark
    pop {r4, r5, r6, r7, r8, r9, r10, pc}
keep:
    push {r4, r5, r6, lr}
    mov r4, r0
    mov r5, r1
    bl GETV
    cmp r0, #OTHER
    bne 1f
    mov r0, r4
    bl key
    bl inlist
    cmp r0, #0
    popne {r4, r5, r6, pc}
1:
    mov r0, r4
    mov r1, r5
    pop {r4, r5, r6, lr}
    b SETV
mark:
    push {r4, lr}
    mov r4, r0
    bl key
    bl inlist
    cmp r0, #0
    popeq {r4, pc}
    mov r0, r4
    mov r1, #OTHER
    pop {r4, lr}
    b SETV
key:
    push {r4, r5, r6, lr}
    mov r4, r0
    bl MONS
    mov r5, r0
    mov r0, r4
    bl FORM
    orr r0, r5, r0, lsl #11
    pop {r4, r5, r6, pc}
inlist:
    adr r1, list
2:
    ldrh r2, [r1], #2
    cmp r2, #0
    moveq r0, #0
    bxeq lr
    cmp r2, r0
    bne 2b
    mov r0, #1
    bx lr
list:

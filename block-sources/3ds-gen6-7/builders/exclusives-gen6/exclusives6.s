.arm
.global _start
_start:
force:
    push {r4, r5, r6, lr}
    mov r4, r0
    mov r5, r1
    bl MONS
    bl inlist
    cmp r0, #0
    movne r5, #OTHER
    mov r0, r4
    mov r1, r5
    pop {r4, r5, r6, lr}
    b SETV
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

    .arm
    .syntax unified
    .text
    .global pg_set
    .global pg_chk
    .global pg_work
    .global pg_wptr

pg_set:
    push {r2, r3, lr}
    adr r2, pg_false
    bl pg_in
    pop {r2, r3, lr}
    bxeq lr
    cmp r1, #0
    b SET_RET

pg_chk:
    push {r2, r3, lr}
    adr r2, pg_false
    bl pg_in
    .if HAS_CHKCLR
    beq 9f
    .else
    moveq r0, #0
    beq 1f
    .endif
    .if HAS_TRUE
    adr r2, pg_true
    bl pg_in
    moveq r0, #1
    .endif
1:
    pop {r2, r3, lr}
    bxeq lr
    cmp r1, #0
    b CHK_RET

    .if HAS_CHKCLR
9:
    .include "chkclr.inc"
    movs r0, #0
    b 1b
    .endif

pg_in:
    ldrb r3, [r0, #CHAMP_BYTE]
    tst r3, #CHAMP_MASK
    beq 3f
2:
    ldrh r3, [r2], #2
    cmp r3, #0
    beq 3f
    cmp r3, r1
    bne 2b
    bx lr
3:
    movs r3, #1
    bx lr

    .if HAS_WORK
pg_work:
    push {r3, r12}
    ldrb r3, [r0, #CHAMP_BYTE]
    tst r3, #CHAMP_MASK
    beq 5f
    adr r3, pg_works
4:
    ldrh r12, [r3]
    cmp r12, #0
    beq 5f
    cmp r12, r1
    addne r3, r3, #8
    bne 4b
    ldrh r12, [r3, #4]
    cmp r12, r2
    ldrhne r12, [r3, #6]
    cmpne r12, r2
    ldrheq r2, [r3, #2]
5:
    pop {r3, r12}
    push {r4, lr}
    b WORK_RET
    .endif

    .if HAS_WPTR
pg_wptr:
    ldrb r3, [r0, #CHAMP_BYTE]
    tst r3, #CHAMP_MASK
    beq 7f
    sub r3, r1, #0x4000
    .include "wptr.inc"
7:
    push {r4, r5, r6, lr}
    b WPTR_RET
    .endif

    .balign 4
    .include "lists.inc"

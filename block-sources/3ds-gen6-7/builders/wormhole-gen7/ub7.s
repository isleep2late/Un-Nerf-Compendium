.arm
.syntax unified
cave:
    tst   r5, #1
    beq   store
    ldr   r3, lit_a
    cmp   r1, r3
    ldreq r1, lit_oa
    beq   store
    ldr   r3, lit_b
    cmp   r1, r3
    ldreq r1, lit_ob
store:
    str   r1, [r2, #0x10]
    bx    lr
lit_a:  .word 0
lit_oa: .word 0
lit_b:  .word 0
lit_ob: .word 0

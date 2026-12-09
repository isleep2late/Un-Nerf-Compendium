.arm
.syntax unified
cw_gift:
    ldr   r12, lit_setv
    b     cw
cw_keep:
    ldr   r12, lit_keep
cw:
    push  {r4, r5, r6, lr}
    mov   r4, r0
    mov   r5, r1
    mov   r6, r12
    ldr   r12, lit_mons
    blx   r12
    ldr   r1, lit_species
    cmp   r0, r1
    bne   old
    mov   r0, r4
    ldr   r12, lit_getv
    blx   r12
    ldr   r1, lit_other
    cmp   r0, r1
    popeq {r4, r5, r6, pc}
    ldr   r12, lit_ctx
    blx   r12
    cmp   r0, #0
    beq   old
    ldr   r0, [r0, #0x1c]
    ldr   r0, [r0, #0x24]
    ldr   r0, [r0, #4]
    add   r0, r0, #0x1400
    add   r0, r0, #0x1d8
    ldr   r1, lit_flag
    ldr   r12, lit_chk
    blx   r12
    cmp   r0, #0
    beq   old
    mov   r0, r4
    ldr   r1, lit_other
    ldr   r12, lit_setv
    blx   r12
    ldr   r0, [r4, #0xc]
    ldr   r1, lit_loc
    ldr   r12, lit_metloc
    pop   {r4, r5, r6, lr}
    bx    r12
old:
    mov   r0, r4
    mov   r1, r5
    mov   r12, r6
    pop   {r4, r5, r6, lr}
    bx    r12
lit_setv:    .word 0
lit_keep:    .word 0
lit_mons:    .word 0
lit_getv:    .word 0
lit_ctx:     .word 0
lit_chk:     .word 0
lit_species: .word 0
lit_other:   .word 0
lit_flag:    .word 0
lit_metloc:  .word 0
lit_loc:     .word 0

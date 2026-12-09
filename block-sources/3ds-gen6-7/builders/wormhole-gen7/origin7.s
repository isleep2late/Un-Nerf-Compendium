.arm
.syntax unified
keep2:
    push  {r4, r5, r6, lr}
    mov   r4, r0
    mov   r5, r1
    ldr   r0, [r4, #0xc]
    bl    keep2
    sub   r0, r0, #212
    cmp   r0, #10
    bhi   out
    mov   r0, r4
    bl    keep2
    bl    keep2
    cmp   r0, #0
    movne r5, #0
out:
    mov   r0, r4
    mov   r1, r5
    pop   {r4, r5, r6, lr}
    b     keep2

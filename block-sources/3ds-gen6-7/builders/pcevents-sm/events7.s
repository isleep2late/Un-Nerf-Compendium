    .arm
    .text
    .global events_hook
events_hook:
    push {r0-r12, lr}
    ldr r0, [r1, #4]
    and r2, r0, #0xFF
    cmp r2, #4
    bne done
    tst r0, #0x200
    bne done
    bl GetInstance
    ldr r0, [r0, #0x1C]
    ldr r1, =SAVE_BIAS
    ldr r0, [r0, #0x24]
    ldr r0, [r0, #4]
    sub r4, r0, r1
    mov r0, r4
    bl GetPokeGiftNum
    cmp r0, #0
    bne done
    mov r0, r4
    bl GetItemGiftNum
    cmp r0, #0
    bne done
    mov r0, r4
    bl GetBPGiftNum
    cmp r0, #0
    bne done
    mov r0, r4
    bl GetMameGiftNum
    cmp r0, #0
    bne done
    ldr r8, =TABLE
    ldr r6, [r8]
    cmp r6, #0
    beq done
    svc 0x28
    eor r0, r0, r0, lsr #11
    eor r0, r0, r0, lsr #5
    lsl r0, r0, #16
    lsr r0, r0, #16
    mul r5, r0, r6
    lsr r5, r5, #16
    mov r7, #0
scan:
    add r2, r8, #4
    add r2, r2, r5, lsl #1
    ldrh r9, [r2]
    lsr r3, r9, #5
    add r3, r4, r3, lsl #2
    ldr r3, [r3, #4]
    and r2, r9, #31
    lsr r3, r3, r2
    tst r3, #1
    beq found
    add r5, r5, #1
    cmp r5, r6
    movhs r5, #0
    add r7, r7, #1
    cmp r7, r6
    blo scan
    b done
found:
    mov r0, r4
    bl GetGiftDataNum
    cmp r0, #0x30
    blo room
    mov r7, #0
drop:
    mov r0, r4
    mov r1, r7
    mov r2, #1
    bl DeleteGiftData
    cmp r0, #0
    bne room
    add r7, r7, #1
    cmp r7, #0x30
    blo drop
    b done
room:
    sub sp, sp, #0x310
    mov r0, #0
    mov r1, sp
    mov r2, #0x208
clear:
    str r0, [r1], #4
    subs r2, r2, #4
    bne clear
    add r3, r5, r5, lsl #5
    add r3, r8, r3, lsl #3
    ldr r2, =CARDS_OFF
    add r3, r3, r2
    mov r2, #0x108
copy:
    ldr r0, [r3], #4
    str r0, [r1], #4
    subs r2, r2, #4
    bne copy
    add r1, sp, #0x208
    ldrh r10, [r1]
    strh r9, [r1]
    mov r0, r4
    mov r1, sp
    bl PushBackGiftData
    add sp, sp, #0x310
    cmp r0, #0
    beq done
    lsr r3, r9, #5
    add r3, r4, r3, lsl #2
    ldr r2, [r3, #4]
    and r1, r9, #31
    mov r0, #1
    orr r2, r2, r0, lsl r1
    str r2, [r3, #4]
    mov r0, r4
    bl GetGiftDataNum
    sub r0, r0, #1
    add r3, r0, r0, lsl #5
    add r3, r4, r3, lsl #3
    add r3, r3, #0x104
    strh r10, [r3]
done:
    pop {r0-r12, lr}
    push {r4-r10, lr}
    b RESUME
    .ltorg

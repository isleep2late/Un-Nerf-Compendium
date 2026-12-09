.arm
.text
.global pce
pce:
    push {r4-r9,lr}
    mov r4,r0
    bl COUNT
    mov r6,r0
    mov r5,#0
1:  cmp r5,r6
    bge 2f
    mov r0,r4
    mov r1,r5
    bl ISUSED
    cmp r0,#0
    beq out
    add r5,r5,#1
    b 1b
2:  ldr r7,tbl
    ldr r8,ncards
    cmp r8,#0
    beq out
    mvn r0,#0
    bl RAND
    mov r1,r8
    mov r2,r1
3:  cmp r2,r0,lsr #1
    movls r2,r2,lsl #1
    bls 3b
4:  cmp r0,r2
    subhs r0,r0,r2
    mov r2,r2,lsr #1
    cmp r2,r1
    bhs 4b
    mov r5,r0
    mov r9,r8
5:  ldr r1,flg
    add r1,r1,r5,lsl #1
    ldrh r1,[r1]
    add r2,r4,#4
    ldrb r3,[r2,r1,lsr #3]
    and r0,r1,#7
    mov ip,#1
    mov ip,ip,lsl r0
    tst r3,ip
    beq 6f
    add r5,r5,#1
    cmp r5,r8
    movhs r5,#0
    subs r9,r9,#1
    bne 5b
    b out
6:  orr r3,r3,ip
    strb r3,[r2,r1,lsr #3]
    cmp r6,#24
    movlo r1,r6
    movhs r1,#23
    add r2,r5,r5,lsl #5
    add r2,r7,r2,lsl #3
    mov r0,r4
    bl SETCARD
out:
    mov r0,r4
    pop {r4-r9,lr}
    b COUNT
tbl:    .word TABLE
flg:    .word FLAGS
ncards: .word NCARDS

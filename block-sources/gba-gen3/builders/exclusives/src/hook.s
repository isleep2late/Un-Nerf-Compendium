	.syntax unified
	.thumb
	.section .text.cave,"ax"
	.align 2

	.global Ex_Wrap
	.thumb_func
Ex_Wrap:
	push {r4, lr}
	lsls r4, r0, #16
	lsrs r4, r4, #16
	bl Ex_Orig
	ldr r0, =Ex_Table
1:
	ldrh r1, [r0]
	cmp r1, #0
	beq 9f
	cmp r1, r4
	beq 2f
	adds r0, #4
	b 1b
2:
	adds r4, r0, #0
	sub sp, #8
	ldrb r0, [r4, #2]
	cmp r0, #0
	beq 3f
	str r0, [sp]
	ldr r0, =EX_ENEMY_PARTY
	movs r1, #EX_MET_GAME
	add r2, sp, #0
	ldr r3, =EX_SET_MON_DATA
	bl Ex_CallR3
3:
	ldrb r0, [r4, #3]
	cmp r0, #0
	beq 4f
	ldr r0, =EX_ENEMY_PARTY
	movs r1, #EX_IVS
	movs r2, #0
	ldr r3, =EX_GET_MON_DATA
	bl Ex_CallR3
	lsls r0, r0, #24
	lsrs r0, r0, #24
	str r0, [sp]
	ldr r0, =EX_ENEMY_PARTY
	movs r1, #EX_IVS
	add r2, sp, #0
	ldr r3, =EX_SET_MON_DATA
	bl Ex_CallR3
	ldr r0, =EX_ENEMY_PARTY
	ldr r3, =EX_CALC_STATS
	bl Ex_CallR3
4:
	add sp, #8
9:
	pop {r4}
	pop {r0}
	bx r0

	.thumb_func
Ex_CallR3:
	bx r3

	.thumb_func
Ex_Orig:
	.incbin "displaced.bin"
	ldr r3, =EX_RESUME
	bx r3

	.pool
	.align 2
	.global Ex_Table
Ex_Table:
	.incbin "table.bin"
	.word 0

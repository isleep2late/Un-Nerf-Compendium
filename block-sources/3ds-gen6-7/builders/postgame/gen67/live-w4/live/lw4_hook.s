@ UNTESTED DRAFT (lane W4-gen6-7, quant9). LIVE hook for the Gens 6-7 REMATCH block (ARM, 3DS).
@ Placed over the call to the trainer party builder that follows the trpoke read (Sun 1.0: 0x41EDA0
@ "bl 0x41E1CC", r2 = the trpoke buffer, r5 = the trainer id). For a REMATCH trainer id it generates the
@ party with lg_generate (livegen 3DS blob) seeded by the game's RNG, rewrites the loaded trpoke records
@ in place (level kept from the baked record = the ladder level), then tail-calls the original builder.
@ Gens 6-7 have no checked free space for blob + table, so this is NOT placed in any build (README).
@ Assemble with -defsym FMT6=1 for the Gen 6 18-byte trpoke record (else Gen 7, 32 bytes).
        .arm
        .syntax unified
        .global lw4_hook
        .equ TID_SLOT, 20          @ stack slot of the caller register that holds the trainer id (r5 -> 4*5)
        .equ BUF_SLOT, 8           @ stack slot of the argument register that holds the trpoke buffer (r2)
.ifdef FMT6
        .equ RECSZ, 18
.else
        .equ RECSZ, 32
.endif
lw4_hook:
        push    {r0-r11, lr}
        ldr     r4, [sp, #BUF_SLOT]
        ldr     r6, [sp, #TID_SLOT]
        ldr     r0, lit_base
        subs    r6, r6, r0
        bmi     done
        ldr     r0, lit_count
        cmp     r6, r0
        bhs     done
        ldr     r0, lit_per
        mov     r7, #0
1:      cmp     r6, r0
        blo     2f
        sub     r6, r6, r0
        add     r7, r7, #1
        b       1b
2:      adr     r0, themes
        ldrb    r7, [r0, r7]
.ifdef FMT6
        ldrb    r8, [r4, #2]
        ldrb    r0, [r4, #3]
.else
        ldrb    r8, [r4, #14]
        ldrb    r0, [r4, #15]
.endif
        orr     r8, r8, r0, lsl #8          @ r8 = ladder level of the baked record
        sub     sp, sp, #280                @ [sp] rng_ctx, sp+4 request (36), sp+40 output (240)
        mov     r0, #0
        mov     r1, #0
3:      str     r0, [sp, r1]
        add     r1, r1, #4
        cmp     r1, #40
        blo     3b
        add     r1, sp, #4
        strb    r7, [r1, #1]                @ theme (0xFF = mixed)
        mov     r0, #0xFF
        strb    r0, [r1, #2]                @ partner none
        mov     r0, #6
        strb    r0, [r1, #3]                @ size 6
        ldr     r0, lit_table
        add     r2, sp, #40
        ldr     r3, lit_rng
        ldr     ip, lit_lg
        blx     ip
        cmp     r0, #0
        ble     out
        mov     r9, r0                      @ members
        add     r10, sp, #40                @ src
        mov     r11, r4                     @ dst
4:
.ifdef FMT6
        mov     r0, #0xFF
        strb    r0, [r11, #0]
        ldrb    r0, [r10, #20]
        cmp     r0, #0xFF
        moveq   r0, #0
        addne   r0, r0, #1
        andne   r0, r0, #0xF
        lslne   r0, r0, #4
        strb    r0, [r11, #1]
        strb    r8, [r11, #2]
        lsr     r0, r8, #8
        strb    r0, [r11, #3]
        ldrh    r0, [r10, #0]
        strb    r0, [r11, #4]
        lsr     r0, r0, #8
        strb    r0, [r11, #5]
        mov     r0, #0
        strb    r0, [r11, #6]
        strb    r0, [r11, #7]
        ldrh    r0, [r10, #14]
        strb    r0, [r11, #8]
        lsr     r0, r0, #8
        strb    r0, [r11, #9]
        mov     r1, #0
5:      add     r0, r10, r1
        ldrb    r0, [r0, #6]
        add     r2, r11, r1
        strb    r0, [r2, #10]
        add     r1, r1, #1
        cmp     r1, #8
        blo     5b
.else
        ldrb    r0, [r10, #20]
        cmp     r0, #0xFF
        moveq   r0, #0
        addne   r0, r0, #1
        andne   r0, r0, #0xF
        lslne   r0, r0, #4
        strb    r0, [r11, #0]
        ldrb    r0, [r10, #21]
        cmp     r0, #0xFF
        moveq   r0, #0
        strb    r0, [r11, #1]
        ldrh    r0, [r10, #26]
        cmp     r0, #252
        movhi   r0, #252
        mov     r1, #2
5:      strb    r0, [r11, r1]
        add     r1, r1, #1
        cmp     r1, #8
        blo     5b
        mvn     r0, #0
        strb    r0, [r11, #8]
        strb    r0, [r11, #9]
        strb    r0, [r11, #10]
        mov     r0, #0x3F
        strb    r0, [r11, #11]              @ IVs 31 x6 = 0x3FFFFFFF
        mov     r0, #0
        strb    r0, [r11, #12]
        strb    r0, [r11, #13]
        strb    r8, [r11, #14]
        lsr     r0, r8, #8
        strb    r0, [r11, #15]
        ldrh    r0, [r10, #0]
        strb    r0, [r11, #16]
        lsr     r0, r0, #8
        strb    r0, [r11, #17]
        mov     r0, #0
        strb    r0, [r11, #18]
        strb    r0, [r11, #19]
        ldrh    r0, [r10, #14]
        strb    r0, [r11, #20]
        lsr     r0, r0, #8
        strb    r0, [r11, #21]
        mov     r0, #0
        strb    r0, [r11, #22]
        strb    r0, [r11, #23]
        mov     r1, #0
6:      add     r0, r10, r1
        ldrb    r0, [r0, #6]
        add     r2, r11, r1
        strb    r0, [r2, #24]
        add     r1, r1, #1
        cmp     r1, #8
        blo     6b
.endif
        add     r10, r10, #40
        add     r11, r11, #RECSZ
        subs    r9, r9, #1
        bne     4b
out:    add     sp, sp, #280
done:   pop     {r0-r11, lr}
        ldr     pc, lit_orig
        .global lit_base
lit_base:   .word 0          @ first REMATCH trainer id
lit_count:  .word 0          @ REMATCH trainers (leaders x per)
lit_per:    .word 0          @ trainers per leader (teams x levels)
lit_table:  .word 0          @ livegen game table address
lit_rng:    .word 0          @ the game's 32-bit random function (called once with r0 = 0)
lit_lg:     .word 0          @ lg_generate (blob base, ARM state)
lit_orig:   .word 0          @ the original party builder
themes:     .space 16, 0xFF  @ leader -> game type id (0xFF mixed)
        .global lw4_hook_end
lw4_hook_end:

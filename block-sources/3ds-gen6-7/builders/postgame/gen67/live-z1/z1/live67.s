@ UNTESTED DRAFT (lane Z1-gen6-7-live, is2l v1.0.4 quant10). LIVE runtime for Gens 6-7 (ARM, 3DS, ARMv6K).
@ Placed after the livegen 3DS blob in the new region that the exheader adds after .bss (see README).
@ Every lit_* word is filled per revision by z1/livez1.py (symbol offsets from the assembled object).
@ Assemble with -defsym FMT6=1 for Gens 6 (18-byte trpoke record, 4-arg file helper + inline reads),
@ else Gen 7 (32-byte trpoke record, 5-arg archive read with the buffer on the stack).
        .arm
        .syntax unified
        .text
        .global z1_start
z1_start:
@ ---------------------------------------------------------------------------------------------------------
@ REMATCH: replaces "bl <party builder>" right after the trpoke read. Registers are the caller's:
@ r2 = trpoke buffer, r1 = trdata (Gen 6), the trainer id in the register lit_tidslot names (byte offset
@ into the saved r0-r12 block; all of them now sit in the REMATCH params block, lit_params). For a REMATCH id: draw one 32-bit value from the game's RNG, generate the
@ team (theme = leader type, 0xFF mixed), rewrite the baked records in place keeping their level (= ladder
@ level), then continue into the original builder with every register as it was.
        .global rematch_hook
rematch_hook:
        push    {r0-r12, lr}                @ 56 bytes, sp stays 8-aligned
        ldr     r5, lit_params              @ REMATCH params block (written only by the REMATCH add-on)
        ldr     r0, [r5, #20]
        str     r0, [sp, #48]               @ the original builder -> saved ip, taken at the end
        ldr     r0, [r5, #0]                @ tidslot
        ldr     r6, [sp, r0]
        ldr     r4, [sp, #8]                @ saved r2 = trpoke buffer
        ldr     r0, [r5, #8]                @ base
        subs    r6, r6, r0
        bmi     rm_done
        ldr     r0, [r5, #12]               @ count
        cmp     r6, r0
        bhs     rm_done
        ldr     r0, [r5, #16]               @ per leader
        mov     r7, #0
1:      cmp     r6, r0
        blo     2f
        sub     r6, r6, r0
        add     r7, r7, #1
        b       1b
2:      add     r0, r5, #24                 @ themes
        ldrb    r7, [r0, r7]                @ theme
        mov     r9, #6                      @ size = the trainer's slot count (Gen 6: trdata count byte)
        ldr     r0, [r5, #4]                @ cntoff
        cmp     r0, #0
        ldrne   r1, [sp, #4]
        ldrbne  r9, [r1, r0]
        cmp     r9, #6
        movhi   r9, #6
        cmp     r9, #0
        beq     rm_done
.ifdef FMT6
        ldrb    r8, [r4, #2]
        ldrb    r0, [r4, #3]
.else
        ldrb    r8, [r4, #14]
        ldrb    r0, [r4, #15]
.endif
        orr     r8, r8, r0, lsl #8          @ ladder level of the baked record
        sub     sp, sp, #296                @ [sp] rng_ctx, sp+8 request (36), sp+48 output (240)
        mov     r0, #0
        mov     r1, #0
3:      str     r0, [sp, r1]
        add     r1, r1, #4
        cmp     r1, #48
        blo     3b
        ldr     r0, lit_rngarg
        ldr     ip, lit_rng
        blx     ip                          @ the game's RNG, once
        .global rm_after_rng
rm_after_rng:
        str     r0, [sp, #16]               @ request +8 = seed
        add     r1, sp, #8
        strb    r7, [r1, #1]
        mov     r0, #0xFF
        strb    r0, [r1, #2]
        strb    r9, [r1, #3]
        ldr     r0, lit_table
        add     r2, sp, #48
        mov     r3, #0                      @ no callback: seed from the request
        ldr     ip, lit_lg
        blx     ip
        cmp     r0, #0
        ble     rm_out
        cmp     r0, r9
        movhi   r0, r9
        mov     r9, r0
        add     r10, sp, #48
        mov     r11, r4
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
        add     r11, r11, #18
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
        strb    r0, [r11, #11]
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
        add     r11, r11, #32
.endif
        add     r10, r10, #40
        subs    r9, r9, #1
        bne     4b
rm_out: add     sp, sp, #296
rm_done:
        pop     {r0-r12, lr}
        bx      ip                          @ the original builder, every argument register as it was

@ ---------------------------------------------------------------------------------------------------------
@ FACILITYHACKMONS: fac_gen(r0 = key, r1 = 16-byte set buffer) -> r0 = 1 (written) / 0 (fall back to the file).
@ key = 0x80000000 | archive << 16 | set number. A 64-entry RAM cache (FIFO) keeps the set generated for a
@ key, so every later read of the same set number (preview, duplicate checks, the battle) gets the same set.
        .global fac_gen
fac_gen:
        push    {r4-r12, lr}                @ 40 bytes
        mov     r4, r0
        mov     r5, r1
        ldr     r6, lit_cache               @ [0] next slot, then 64 x {u32 key, u8 set[16]}
        mov     r7, #0
1:      add     r8, r6, #4
        add     r8, r8, r7, lsl #4
        add     r8, r8, r7, lsl #2
        ldr     r0, [r8]
        cmp     r0, r4
        beq     fg_copy
        add     r7, r7, #1
        cmp     r7, #64
        blo     1b
        sub     sp, sp, #288                @ [sp] ctx, sp+8 request, sp+48 output
        mov     r0, #0
        mov     r1, #0
2:      str     r0, [sp, r1]
        add     r1, r1, #4
        cmp     r1, #48
        blo     2b
        ldr     r0, lit_rngarg
        ldr     ip, lit_rng
        blx     ip
        .global fg_after_rng
fg_after_rng:
        str     r0, [sp, #16]
        add     r1, sp, #8
        mov     r0, #1
        strb    r0, [r1, #0]                @ mode 1 = facility single set
        strb    r0, [r1, #3]                @ size 1
        mov     r0, #0xFF
        strb    r0, [r1, #1]                @ theme mixed
        strb    r0, [r1, #2]                @ partner none
        mov     r0, #2
        strb    r0, [r1, #4]                @ item clause
        ldr     r0, lit_table
        add     r2, sp, #48
        mov     r3, #0
        ldr     ip, lit_lg
        blx     ip
        cmp     r0, #1
        blt     fg_fail
        ldr     r7, [r6]
        and     r7, r7, #63
        add     r0, r7, #1
        and     r0, r0, #63
        str     r0, [r6]
        add     r8, r6, #4
        add     r8, r8, r7, lsl #4
        add     r8, r8, r7, lsl #2
        str     r4, [r8]
        add     r10, sp, #48                @ member 0
        add     r11, r8, #4                 @ set record
        ldrh    r0, [r10, #0]
        strh    r0, [r11, #0]               @ species
        ldrh    r0, [r10, #6]
        strh    r0, [r11, #2]
        ldrh    r0, [r10, #8]
        strh    r0, [r11, #4]
        ldrh    r0, [r10, #10]
        strh    r0, [r11, #6]
        ldrh    r0, [r10, #12]
        strh    r0, [r11, #8]               @ moves
        ldrb    r0, [r10, #22]              @ role -> EV spread flags (as the POOL sets)
        cmp     r0, #3
        adrls   r1, evflags
        ldrbls  r0, [r1, r0]
        movhi   r0, #0x3F
        strb    r0, [r11, #10]
        ldrb    r0, [r10, #21]
        cmp     r0, #0xFF
        moveq   r0, #0
        strb    r0, [r11, #11]              @ nature
        ldrh    r0, [r10, #14]
        strh    r0, [r11, #12]              @ item
        ldrb    r0, [r10, #38]
        strh    r0, [r11, #14]              @ form
        add     sp, sp, #288
fg_copy:
        mov     r1, #0
3:      add     r0, r8, r1
        ldrb    r0, [r0, #4]
        strb    r0, [r5, r1]
        add     r1, r1, #1
        cmp     r1, #16
        blo     3b
        mov     r0, #1
        pop     {r4-r12, pc}
fg_fail:
        add     sp, sp, #288
        mov     r0, #0
        pop     {r4-r12, pc}
evflags: .byte 0x0A, 0x18, 0x25, 0x09      @ PHYS SPEC WALL GLUE (POOL_EV_FLAGS)

.ifdef FMT6
@ Gen 6 file helper ReadFile(r0 heap, r1 archive, r2 file, r3 buffer): entry hook (its first instruction moved here).
        .global fac_entry
fac_entry:
        ldr     ip, lit_setA
        cmp     r1, ip
        ldrne   ip, lit_setB
        cmpne   r1, ip
        bne     fe_orig
        push    {r0-r3, r12, lr}
        lsl     r0, r2, #16
        lsr     r0, r0, #16
        orr     r0, r0, r1, lsl #16
        orr     r0, r0, #0x80000000
        mov     r1, r3
        bl      fac_gen
        cmp     r0, #0
        pop     {r0-r3, r12, lr}
        bxne    lr
fe_orig:
        .global fac_displaced
fac_displaced:
        .word   0                           @ the function's first instruction (copied by the builder)
        ldr     pc, lit_fcont

@ Gen 6 inline read(r0 file object, r1 file, r2 buffer) after the sets archive was opened: call-site hook.
        .global fac_inline
fac_inline:
        push    {r0-r3, r12, lr}
        lsl     r0, r1, #16
        lsr     r0, r0, #16
        ldr     r3, lit_inlarch
        orr     r0, r0, r3, lsl #16
        orr     r0, r0, #0x80000000
        mov     r1, r2
        bl      fac_gen
        cmp     r0, #0
        pop     {r0-r3, r12, lr}
        movne   r0, #16
        bxne    lr
        ldr     pc, lit_inlread
.else
@ Gen 7 archive read(r0, r1, r2 archive, r3 file, [sp] buffer): entry hook (its first instruction moved here).
        .global fac_entry
fac_entry:
        ldr     ip, lit_setA
        cmp     r2, ip
        ldrne   ip, lit_setB
        cmpne   r2, ip
        bne     fe_orig
        push    {r0-r3, r12, lr}
        lsl     r0, r3, #16
        lsr     r0, r0, #16
        orr     r0, r0, r2, lsl #16
        orr     r0, r0, #0x80000000
        ldr     r1, [sp, #24]               @ the caller's stack argument (buffer)
        bl      fac_gen
        cmp     r0, #0
        pop     {r0-r3, r12, lr}
        bxne    lr
fe_orig:
        .global fac_displaced
fac_displaced:
        .word   0
        ldr     pc, lit_fcont
.endif

@ ---------------------------------------------------------------------------------------------------------
        .align  2
        .global lits
lits:
lit_table:   .word 0    @ +0  livegen table (in this region)
lit_lg:      .word 0    @ +4  lg_generate (blob base, ARM)
lit_rng:     .word 0    @ +8  the game's RNG function
lit_rngarg:  .word 0    @ +12 r0 for it (Gen 6 GlobalRand(max): 0xFFFFFFFF; Gen 7 Rand64(): 0)
lit_cache:   .word 0    @ +16 RAM cache (RW page before the region)
lit_params:  .word 0    @ +20 REMATCH params block: tidslot, cntoff, base, count, per, builder, themes[16]
lit_setA:    .word 0    @ +24 facility sets archive A
lit_setB:    .word 0    @ +28 facility sets archive B
lit_fcont:   .word 0    @ +32 facility read function + 4
lit_inlarch: .word 0    @ +36 Gen 6 inline sites' archive
lit_inlread: .word 0    @ +40 Gen 6 inline read function
        .global z1_end
z1_end:

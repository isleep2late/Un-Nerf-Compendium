
; ---- form A: one rst $28 handler serves every hook --------------------------
; $0028: ld d,h / ld e,l / ld hl, UncRematchFormADispatch / ld b, $22 /
;        call Bankswitch / ld a,[hl] / cp $fe / ret
; Each hook is "rst $28" + nops over one retail instruction. On entry here:
; de = the caller's hl; [sp+3] = the caller's bank; [sp+6] = return address
; (hook + 1), which names the hook. Each part returns hl so that the handler's
; "ld a, [hl] / cp $fe" gives what the replaced instruction would have.
MACRO unc_fa_site ; \1 bank (0: any), \2 return address, \3 part
	ld a, c
	cp LOW(\2)
	jr nz, .no\@
	ld a, b
	cp HIGH(\2)
	jr nz, .no\@
IF \1 != 0
	ld a, [wUncRematchScratch + 3]
	cp \1
	jr nz, .no\@
ENDC
	jp \3
.no\@
ENDM

UncRematchFormADispatch::
	ld hl, sp + 3
	ld a, [hli]
	ld [wUncRematchScratch + 3], a
	inc hl
	inc hl
	ld a, [hli]
	ld c, a
	ld b, [hl]
	unc_fa_site 0, SITE_Talk + 1, UncRematchFATalk
	unc_fa_site SITE_Crit_BANK, SITE_Crit + 1, UncRematchFACrit
	unc_fa_site SITE_EnemyMon_BANK, SITE_EnemyMon + 1, UncRematchFAEnemyMon
	unc_fa_site SITE_Victory_BANK, SITE_Victory + 1, UncRematchFAVictory
	unc_fa_site SITE_AI_BANK, SITE_AI + 1, UncRematchFAAI
	unc_fa_site SITE_ReadTrainer_BANK, SITE_ReadTrainer + 1, UncRematchFAReadTrainer
	ld h, d
	ld l, e
	ret

; DisplayTextID, after the text address is read (de): a leader's own text
UncRematchFATalk:
	ld a, [wNumHoFTeams]
	and a
	jr z, .orig
	ld a, [wCurMap]
	ld b, a
	ld hl, UncRematchFormATalk
.loop
	ld a, [hli]
	cp $ff
	jr z, .orig
	cp b
	jr nz, .skip3
	ld a, [hli]
	cp e
	jr nz, .skip2
	ld a, [hli]
	cp d
	jr nz, .skip1
	ld a, [hl]
	push de
	ld e, a
	call UncRematchOffer
	pop de
	jr nc, .orig
	ld hl, UNC_RM_EMPTY_TEXT ; the battle starts: the leader's own text is not shown
	ld [hl], $50 ; "@", the text end
	ret
.skip3
	inc hl
.skip2
	inc hl
.skip1
	inc hl
	jr .loop
.orig
	ld h, d
	ld l, e
	ret

; CriticalHitTest: "ld a, [wEnemyMonSpecies]" (then jr nz, .handleEnemy)
UncRematchFACrit:
	ld hl, wBattleMonSpecies
	ldh a, [hWhoseTurn]
	and a
	ret z
	ld a, [wEnemyMonSpecies]
	push af
	call UncRematchCritSpecies
	ld b, a
	pop af
	cp b
	ld hl, wEnemyMonSpecies
	ret z
	ld hl, wUncRematchScratch + 4
	ld [hl], b
	ret

UncRematchFAEnemyMon:
	call UncRematchFixEnemyMon
	ld hl, wEnemyMonLevel
	ret

UncRematchFAVictory:
	call UncRematchVictory
	ld hl, MoneyForWinningText
	ret

; AIEnemyTrainerChooseMoves: "ld hl, TrainerClassMoveChoiceModifications"
UncRematchFAAI:
	ld hl, TrainerClassMoveChoiceModifications
	ld a, [wUncRematchActive]
	and a
	ret z
	ld hl, sp + 6
	ld a, LOW(SITE_AI_readTrainerClassData)
	ld [hli], a
	ld [hl], HIGH(SITE_AI_readTrainerClassData)
	ld hl, UNC_RM_LORELEI_ENTRY ; Lorelei's move-choice entry (1, 2, 3)
	ret

; ReadTrainer: "ld a, [wLinkState] / and a / ret nz"
UncRematchFAReadTrainer:
	ld a, [wLinkState]
	and a
	jr nz, .link
	call UncRematchBuildParty
	ret nc
	ld bc, SITE_ReadTrainer_FinishUp
	jr .setret
.link
	xor a
	ld [wUncRematchActive], a
	ld bc, SITE_ReadTrainer_ret
.setret
	ld hl, sp + 6
	ld [hl], c
	inc hl
	ld [hl], b
	ret

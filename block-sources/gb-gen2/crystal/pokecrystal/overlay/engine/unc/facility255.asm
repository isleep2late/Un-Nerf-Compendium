; =====================================================================
; UNC FACILITY255 block, Crystal Battle Tower (is2l v1.0.4, lane D2-gen2).
; UNTESTED DRAFT. Switch: DEF UNC_FACILITY255 EQU 1 in includes.asm.
; Only acts when the LEVEL255 block is in the ROM (checked at run time
; from its code at $0063); without it the tower keeps the Un-Nerf rule.
; - Opponents: every Battle Tower opponent is level 255 (stats recomputed
;   from its own DVs and Stat Exp, HP full).
; - Player: the Un-Nerf auto-level rule (party set to the chosen level
;   group) is re-targeted to 255, and the resume-time level check that
;   compares the party with the level group is lifted.
; The Battle Tower is the only solo facility in Crystal; link and
; mobile modes are not touched.
; =====================================================================

SECTION "UNC Facility255", ROMX[$4000], BANK[$76]

DEF UNC_F255_LEVEL EQU 255 ; editable

; carry if the LEVEL255 block is in the ROM
UNCF255_Present:
	ld a, [$0063]
	cp 1
	ccf
	ret

UNCF255_Opp:
	call UNCF255_Present
	ret nc
	ldh a, [rWBK]
	push af
	ld a, BANK(wOTPartyMons)
	ldh [rWBK], a
	ld hl, wOTPartyMon1
	ld a, [wOTPartyCount]
	and a
	jr z, .done
	ld c, a
.loop
	push bc
	push hl
	ld a, [hl]
	ld [wCurSpecies], a
	call GetBaseData
	pop hl
	push hl
	ld de, MON_LEVEL
	add hl, de
	ld a, UNC_F255_LEVEL
	ld [hl], a
	ld [wCurPartyLevel], a
	pop hl
	push hl
	ld de, MON_MAXHP
	add hl, de
	ld d, h
	ld e, l
	pop hl
	push hl
	ld bc, MON_STAT_EXP - 1
	add hl, bc
	ld b, TRUE
	predef CalcMonStats
	pop hl
	push hl
	ld de, MON_MAXHP
	add hl, de
	ld a, [hli]
	ld b, a
	ld c, [hl]
	pop hl
	push hl
	ld de, MON_HP
	add hl, de
	ld [hl], b
	inc hl
	ld [hl], c
	pop hl
	ld de, PARTYMON_STRUCT_LENGTH
	add hl, de
	pop bc
	dec c
	jr nz, .loop
.done
	pop af
	ldh [rWBK], a
	ret


SECTION "UNC Facility255 Hooks 5c", ROMX[$7F00], BANK[$5c]

; RunBattleTowerTrainer: replaces call UnNerfBTAutoLevel
UNCF255PlayerStub::
IF DEF(UNC_FACILITY255_ROOM)
	jp UnNerfBTAutoLevel
ELSE
	farcall UNCF255_Present
	jp nc, UnNerfBTAutoLevel
	ld a, UNC_F255_LEVEL
	jp UnNerfBTAutoLevel.set_level
ENDC

; RunBattleTowerTrainer: replaces call ReadBTTrainerParty
UNCF255OppStub::
IF DEF(UNC_FACILITY255_ROOM)
	jp ReadBTTrainerParty
ELSE
	call ReadBTTrainerParty
	farcall UNCF255_Opp
	ret
ENDC

; BattleTowerAction_LevelCheck: replaces farcall BattleTower_LevelCheck
UNCF255LevelCheckStub::
	farcall UNCF255_Present
	jr nc, .retail
	and a
	ret
.retail
	farcall BattleTower_LevelCheck
	ret

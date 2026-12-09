; =====================================================================
; UNC REMATCH block (is2l v1.0.4, lane D2-gen2). UNTESTED DRAFT.
; Switch: DEF UNC_REMATCH EQU 1 in includes.asm (comment it out to drop
; the block; the ROM is then byte-identical to the build without it).
; After the first Champion win (EVENT_BEAT_ELITE_FOUR) every Johto and
; Kanto Gym Leader (once beaten), each Elite Four member, Lance and Red
; offer a rematch (yes/no; "no" runs the retail script). One of the N
; generated teams is picked at battle start; the level follows the
; leader's count of won rematches (ladder below). Each win counts; a Gym
; Leader with a TM gives it again with the game's own give-item script
; (added to the TM pocket; full pocket = the game's own message).
; Teams: rematch/out/<game>.json (MultiBot/PsyMew generator), DVs 15,
; Stat Exp 65535. Trainer AI: every leader class already carries the
; game's strongest AI layer set (the same one as Red), so it is kept.
; Everything sits in bank $75 plus three fixed hook stubs; the level
; ladder only goes past 100 when the LEVEL255 block is in the ROM
; (checked at run time from its code at $0063, so the bytes of this
; block do not depend on LEVEL255).
; =====================================================================

SECTION "UNC Rematch", ROMX[$4000], BANK[$75]

; ---------------- editable table (one place) ----------------
; level for round 1, 2, 3, 4, 5, 6 (round 7 and later use the last one)
UNCRematchLadder:
	db 100, 100, 150, 200, 250, 255
DEF UNC_RM_LADDER_LEN  EQU 6
DEF UNC_RM_LEVEL_NO255 EQU 100 ; every round when LEVEL255 is not in the ROM
DEF UNC_RM_TEAMS       EQU 8   ; N generated teams per leader (UNCRematchTeams)
; -------------------------------------------------------------

DEF UNC_RM_MON_BYTES  EQU 6 ; species, item, 4 moves
DEF UNC_RM_TEAM_BYTES EQU PARTY_LENGTH * UNC_RM_MON_BYTES
DEF UNC_RM_ENTRY      EQU 11
DEF UNC_RM_MODE       EQU 2
DEF UNC_RM_ITEM       EQU 3
DEF UNC_RM_EVENT      EQU 4
DEF UNC_RM_SCRIPT     EQU 6
DEF UNC_RM_WINTEXT    EQU 9
ASSERT UNC_RM_LADDER_LEN >= 1

; a = leader index -> hl = its entry
UNCRematch_Entry:
	ld hl, UNCRematchLeaders
	ld bc, UNC_RM_ENTRY
	jp AddNTimes

; de = event -> nz if set (clobbers bc, de, hl)
UNCRematch_CheckEvent:
	ld b, CHECK_FLAG
	call EventFlagAction
	ld a, c
	and a
	ret

; Talk hook. b:de = script of the object talked to.
; Returns b:de = the script to run (the original one, or the rematch offer).
UNCRematch_Talk:
	ld a, b
	ld [wUNCRematchOrigScript], a
	ld a, e
	ld [wUNCRematchOrigScript + 1], a
	ld a, d
	ld [wUNCRematchOrigScript + 2], a
	ld a, [wUNCRematchArmed]
	and a
	jr nz, .keep
	ld de, EVENT_BEAT_ELITE_FOUR
	call UNCRematch_CheckEvent
	jr z, .keep
	ld hl, UNCRematchLeaders
	ld c, 0
.loop
	ld a, [hl]
	cp -1
	jr z, .keep
	push hl
	ld de, UNC_RM_MODE
	add hl, de
	ld a, [hl]
	and a
	jr nz, .next
	ld de, UNC_RM_SCRIPT - UNC_RM_MODE
	add hl, de
	ld a, [wUNCRematchOrigScript]
	cp [hl]
	jr nz, .next
	inc hl
	ld a, [wUNCRematchOrigScript + 1]
	cp [hl]
	jr nz, .next
	inc hl
	ld a, [wUNCRematchOrigScript + 2]
	cp [hl]
	jr nz, .next
	pop hl
	push hl
	push bc
	ld de, UNC_RM_EVENT
	add hl, de
	ld a, [hli]
	ld e, a
	ld d, [hl]
	call UNCRematch_CheckEvent
	pop bc
	jr z, .next
	pop hl
	ld a, c
	inc a
	ld [wUNCRematchPending], a
	ld b, BANK(UNCRematchTalkScript)
	ld de, UNCRematchTalkScript
	ret
.next
	pop hl
	ld de, UNC_RM_ENTRY
	add hl, de
	inc c
	jr .loop
.keep
	ld a, [wUNCRematchOrigScript]
	ld b, a
	ld a, [wUNCRematchOrigScript + 1]
	ld e, a
	ld a, [wUNCRematchOrigScript + 2]
	ld d, a
	ret

; loadtrainer hook (Elite Four, Lance, Red: their battles stay in the
; retail script). Carry: b:de = offer script to call before the battle.
UNCRematch_LoadTrainer:
	ld a, [wUNCRematchArmed]
	and a
	ret nz
	ld de, EVENT_BEAT_ELITE_FOUR
	call UNCRematch_CheckEvent
	ret z
	ld hl, UNCRematchLeaders
	ld c, 0
.loop
	ld a, [hl]
	cp -1
	jr z, .no
	ld b, a
	ld a, [wOtherTrainerClass]
	cp b
	jr nz, .next
	inc hl
	ld a, [wOtherTrainerID]
	cp [hl]
	inc hl
	jr nz, .next2
	ld a, [hl]
	dec hl
	dec hl
	and a
	jr z, .next
	ld a, c
	inc a
	ld [wUNCRematchPending], a
	ld b, BANK(UNCRematchAskScript)
	ld de, UNCRematchAskScript
	scf
	ret
.next2
	dec hl
	dec hl
.next
	ld de, UNC_RM_ENTRY
	add hl, de
	inc c
	jr .loop
.no
	and a
	ret

UNCRematch_ArmPending:
	ld a, [wUNCRematchPending]
	ld [wUNCRematchArmed], a
	ret

; Talk-mode battle set-up (what loadtrainer + winlosstext do).
UNCRematch_StartFromPending:
	ld a, [wUNCRematchPending]
	ld [wUNCRematchArmed], a
	dec a
	call UNCRematch_Entry
	ld a, (1 << BATTLESCRIPT_SCRIPTED_F) | (1 << BATTLESCRIPT_WILD_F)
	ld [wBattleScriptFlags], a
	ld a, [hli]
	ld [wOtherTrainerClass], a
	ld a, [hli]
	ld [wOtherTrainerID], a
	ld de, UNC_RM_WINTEXT - 2
	add hl, de
	ld a, [hli]
	ld [wWinTextPointer], a
	ld a, [hl]
	ld [wWinTextPointer + 1], a
	xor a
	ld [wLossTextPointer], a
	ld [wLossTextPointer + 1], a
	ret

UNCRematch_RewardToScriptVar:
	ld a, [wUNCRematchPending]
	dec a
	call UNCRematch_Entry
	ld de, UNC_RM_ITEM
	add hl, de
	ld a, [hl]
	ld [wScriptVar], a
	ret

UNCRematch_JumpLeader:
	ld a, [wUNCRematchPending]
	dec a
	call UNCRematch_Entry
	ld de, UNC_RM_SCRIPT
	add hl, de
	ld a, [hli]
	ld [wScriptBank], a
	ld a, [hli]
	ld [wScriptPos], a
	ld a, [hl]
	ld [wScriptPos + 1], a
	ret

UNCRematch_JumpOriginal:
	ld a, [wUNCRematchOrigScript]
	ld [wScriptBank], a
	ld a, [wUNCRematchOrigScript + 1]
	ld [wScriptPos], a
	ld a, [wUNCRematchOrigScript + 2]
	ld [wScriptPos + 1], a
	ret

; reloadmapafterbattle hook (won battles only). d = the battle's script flags.
UNCRematch_AfterWin:
	ld a, [wUNCRematchInBattle]
	and a
	ret z
	ld c, a
	xor a
	ld [wUNCRematchInBattle], a
	ld a, d
	and (1 << BATTLESCRIPT_SCRIPTED_F) | (1 << BATTLESCRIPT_WILD_F)
	cp (1 << BATTLESCRIPT_SCRIPTED_F) | (1 << BATTLESCRIPT_WILD_F)
	ret nz
	dec c
	ld b, 0
	ld hl, wUNCRematchWins
	add hl, bc
	ld a, [hl]
	inc a
	ret z
	ld [hl], a
	ret

; Party build: fill wUNCRematchBuffer in the TrainerType4 format
; (level, species, item, 4 moves) x 6, $ff.
UNCRematch_FillBuffer:
	ld a, [wUNCRematchInBattle]
	dec a
	ld c, a
	ld b, 0
	ld hl, wUNCRematchWins
	add hl, bc
	ld a, [hl]
	cp UNC_RM_LADDER_LEN
	jr c, .in_ladder
	ld a, UNC_RM_LADDER_LEN - 1
.in_ladder
	ld e, a
	ld d, 0
	ld hl, UNCRematchLadder
	add hl, de
	ld a, [hl]
	ld [wUNCRematchLevel], a
IF DEF(UNC_POSTGAME)
	ld a, [$0063] ; LEVEL255 block code starts ld a, [wBaseGrowthRate] ($FA)
	cp $fa ; E3: in the post-game variants $0063 holds the Un-Nerf map-entry hook when LEVEL255 is out, so test the opcode
	jr z, .level_ok
ELSE
	ld a, [$0063] ; LEVEL255 block code (zero when the block is not in the ROM)
	and a
	jr nz, .level_ok
ENDC
	ld a, UNC_RM_LEVEL_NO255
	ld [wUNCRematchLevel], a
.level_ok
IF DEF(UNC_REMATCH_LIVE)
	jp UNCRematch_LiveBuffer
ELSE
	ld a, e
.got_team
	ld b, UNC_RM_TEAMS
.mul
	add c
	dec b
	jr nz, .mul
	ld hl, UNCRematchTeams
	ld bc, UNC_RM_TEAM_BYTES
	call AddNTimes
	ld de, wUNCRematchBuffer
	ld b, PARTY_LENGTH
.mon
	ld a, [wUNCRematchLevel]
IF !DEF(UNC_RM_D2_COMPAT)
	cp 255
	jr c, .lv
	dec a ; 254 here: TrainerType4 reads $ff as the end; FixStats writes 255
.lv
ENDC
	ld [de], a
	inc de
	ld c, UNC_RM_MON_BYTES
.byte
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .byte
	dec b
	jr nz, .mon
	ld a, -1
	ld [de], a
	ret
ENDC

IF DEF(UNC_REMATCH_LIVE)
; ---- LIVE (default, lane W1): the team is generated now, at battle start (after
; the battle transition, with the battle music playing), by the on-the-fly
; generator (rematch/livegen, livegen.asm as instance LGR, same bank as its
; table), seeded with four bytes of the game's Random. Request: the leader's
; theme type (mixed for Lance, Blue and Red), 6 members. The members go into
; wUNCRematchBuffer in the TrainerType4 format the POOL path writes. The
; generator's RAM lies over the "Overworld Map" union (the map blocks are
; reloaded after every battle by MAPSETUP_RELOADMAP).
; c = leader index; wUNCRematchLevel is set.
UNCRematch_LiveBuffer:
	ld b, 0
	ld hl, UNCRematchLiveThemes
	add hl, bc
	ld a, [hl]
	push af
	ld hl, wUNCLGReq
	ld b, 36
	xor a
.clr
	ld [hli], a
	dec b
	jr nz, .clr
	pop af
	ld [wUNCLGReq + 1], a ; theme (game type id, $ff mixed)
	ld a, $ff
	ld [wUNCLGReq + 2], a ; no partner type
	ld a, PARTY_LENGTH
	ld [wUNCLGReq + 3], a
	ld hl, wUNCLGReq + 8
	ld b, 4
.seed
	push hl
	push bc
	call Random
	pop bc
	pop hl
	ld [hli], a
	dec b
	jr nz, .seed
	ld hl, UNCRematchLGTable
	ld de, wUNCLGReq
	call LGR_LG_Generate
	and a
	jr z, .fail
	cp PARTY_LENGTH + 1
	jr nc, .fail
	ld c, a
	ld hl, LGR_wLGOut
	ld de, wUNCRematchBuffer
.mon
	push bc
	ld a, [wUNCRematchLevel]
	cp 255
	jr c, .lv
	dec a ; 254 here: TrainerType4 reads $ff as the end; FixStats writes 255
.lv
	ld [de], a
	inc de
	ld a, [hl] ; species
	ld [de], a
	inc de
	push hl
	ld bc, 14
	add hl, bc
	ld a, [hl] ; item
	ld [de], a
	inc de
	pop hl
	push hl
	ld bc, 6
	add hl, bc
	ld b, NUM_MOVES
.mv
	ld a, [hli] ; move (low byte)
	inc hl
	ld [de], a
	inc de
	dec b
	jr nz, .mv
	pop hl
	ld bc, 40
	add hl, bc
	pop bc
	dec c
	jr nz, .mon
	ld a, -1
	ld [de], a
	ret
.fail ; not reached with the shipped table; an empty buffer keeps the game alive
	ld a, -1
	ld [wUNCRematchBuffer], a
	ret

; LIVE: the six stats at de from wBaseStats (GetBaseData just ran) and
; wCurPartyLevel, with DVs 15 and Stat Exp 65535 (square-root term 63), the
; Gen 2 formula of CalcMonStatC and its 999 cap; computed directly (Gold and
; Silver's CalcMonStatC finds the square root with a multiply loop, about
; 0.9 s per member with Stat Exp 65535).
UNCRematch_LiveStats:
	ld hl, wBaseStats
	xor a
	ld [wUNCLGStatI], a
.stat
	ld a, [hli]
	push hl
	push de
	ld l, a
	ld h, 0
	ld bc, 15
	add hl, bc
	add hl, hl
	ld bc, 63
	add hl, bc
	ld a, [wCurPartyLevel]
	call UNCRematch_Mul8
	call UNCRematch_Div100
	ld a, [wUNCLGStatI]
	and a
	ld bc, 5
	jr nz, .add
	ld a, [wCurPartyLevel]
	add 10
	ld c, a
	ld a, 0
	adc 0
	ld b, a
.add
	add hl, bc
	ld a, h
	cp HIGH(MAX_STAT_VALUE)
	jr c, .ok
	jr nz, .cap
	ld a, l
	cp LOW(MAX_STAT_VALUE) + 1
	jr c, .ok
.cap
	ld hl, MAX_STAT_VALUE
.ok
	pop de
	ld a, h
	ld [de], a
	inc de
	ld a, l
	ld [de], a
	inc de
	pop hl
	ld a, [wUNCLGStatI]
	inc a
	ld [wUNCLGStatI], a
	cp NUM_STATS
	jr nz, .stat
	ret

; hl = x, a = multiplier -> c:h:l = x * a (24-bit)
UNCRematch_Mul8:
	ld d, h
	ld e, l
	ld hl, 0
	ld c, 0
	ld b, 8
.m
	add hl, hl
	rl c
	rla
	jr nc, .s
	add hl, de
	jr nc, .s
	inc c
.s
	dec b
	jr nz, .m
	ret

; c:h:l = dividend -> c:h:l = dividend / 100 (b = remainder)
UNCRematch_Div100:
	ld b, 0
	ld e, 24
.d
	add hl, hl
	rl c
	rl b
	ld a, b
	cp 100
	jr c, .n
	sub 100
	ld b, a
	inc l
.n
	dec e
	jr nz, .d
	ret

; theme type per leader (order of UNCRematchLeaders; rematch/rosters.py GEN2_JOHTO + GEN2_KANTO)
UNCRematchLiveThemes:
	db FLYING, BUG, NORMAL, GHOST, FIGHTING, STEEL, ICE, DRAGON ; Johto Gym Leaders
	db PSYCHIC_TYPE, POISON, FIGHTING, DARK, $ff ; Will, Koga, Bruno, Karen, Lance
	db ELECTRIC, PSYCHIC_TYPE, GRASS, POISON, WATER, ROCK, FIRE, $ff, $ff ; Kanto, Blue, Red
ASSERT UNC_RM_NUM_LEADERS == 22

INCLUDE "engine/unc/livegen_lgr.inc"
UNCRematchLGTable:
IF DEF(_GOLD)
	INCBIN "data/unc/livegen_gold.lgt"
ELIF DEF(_SILVER)
	INCBIN "data/unc/livegen_silver.lgt"
ELSE
	INCBIN "data/unc/livegen_crystal.lgt"
ENDC

PUSHS
SECTION UNION "Overworld Map", WRAM0
	ds 917 ; LGR (livegen) RAM
wUNCLGReq:: ds 36
wUNCLGStatI:: db
POPS
ASSERT LGR_wLGEnd <= wUNCLGReq
ENDC

; DVs 15 / Stat Exp 65535 on every enemy mon, stats recomputed, HP full.
UNCRematch_FixStats:
	ld hl, wOTPartyMon1
	ld a, [wOTPartyCount]
	and a
	ret z
	ld c, a
.loop
	push bc
	push hl
	ld de, MON_STAT_EXP
	add hl, de
	ld a, $ff
	ld b, NUM_EXP_STATS * 2 + 2 ; Stat Exp, then the two DV bytes
.ff
	ld [hli], a
	dec b
	jr nz, .ff
	pop hl
	push hl
	ld a, [hl]
	ld [wCurSpecies], a
	call GetBaseData
	pop hl
	push hl
	ld de, MON_LEVEL
	add hl, de
IF !DEF(UNC_RM_D2_COMPAT)
	ld a, [wUNCRematchLevel] ; the ladder level (255 included; the buffer holds 254 for 255)
	ld [hl], a
ENDC
	ld a, [hl]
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
IF DEF(UNC_REMATCH_LIVE)
	call UNCRematch_LiveStats
ELSE
	predef CalcMonStats
ENDC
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
	ret

UNCRematchTalkScript:
	faceplayer
	opentext
	writetext UNCRematchAskText
	yesorno
	iffalse .no
	writetext UNCRematchGoText
	waitbutton
	closetext
	callasm UNCRematch_StartFromPending
	startbattle
	reloadmapafterbattle
	callasm UNCRematch_RewardToScriptVar
	opentext
	writetext UNCRematchWonText
	iffalse .no_item
	promptbutton
	verbosegiveitem ITEM_FROM_MEM
	closetext
	callasm UNCRematch_JumpLeader
	end
.no_item
	waitbutton
	closetext
	callasm UNCRematch_JumpLeader
	end
.no
	closetext
	callasm UNCRematch_JumpOriginal
	end

UNCRematchAskScript:
	opentext
	writetext UNCRematchAskText
	yesorno
	iffalse .no
	callasm UNCRematch_ArmPending
.no
	closetext
	end

UNCRematchAskText:
	text "Want a rematch?"
	line "I'll use a team"
	cont "with no limits!"
	done

UNCRematchGoText:
	text "Then let's go!"
	done

UNCRematchWonText:
	text "You beat my"
	line "no-limits team!"
	done

IF DEF(_GOLD)
INCLUDE "data/unc/rematch_gold.asm"
ELSE
INCLUDE "data/unc/rematch_silver.asm"
ENDC
ASSERT UNC_RM_NUM_LEADERS <= 32


; ---------------- hook stubs (fixed addresses in free space) ----------------
SECTION "UNC Rematch Hooks 25", ROMX[$7F90], BANK[$25]

; TryObjectEvent.script: a:hl = the object's script
UNCRematchTalkStub::
	ld b, a
	ld d, h
	ld e, l
	farcall UNCRematch_Talk
	ld a, b
	ld h, d
	ld l, e
	jp CallScript

; end of Script_loadtrainer
UNCRematchLoadTrainerStub::
	ld [wOtherTrainerID], a
	farcall UNCRematch_LoadTrainer
	ret nc
	jp ScriptCall

; Script_reloadmapafterbattle.done (d = the battle's script flags)
UNCRematchAfterBattleStub::
	farcall UNCRematch_AfterWin
	jp Script_reloadmap

SECTION "UNC Rematch Hooks 0e", ROMX[$7F00], BANK[$0e]

; first instruction of ReadTrainerParty
UNCRematchReadPartyStub::
	ld a, [wUNCRematchArmed]
	and a
	jr nz, .rematch
	ld [wUNCRematchInBattle], a
IF DEF(UNC_GYMTEAMS)
	farcall UNCGym_FillBuffer
	jr c, .gym
ENDC
IF DEF(_GOLD) || DEF(_SILVER)
	ld a, [wLinkMode]
ELSE
	ld a, [wInBattleTowerBattle]
ENDC
	ret

.rematch
	ld [wUNCRematchInBattle], a
	xor a
	ld [wUNCRematchArmed], a
IF DEF(UNC_GYMTEAMS)
	farcall UNCRematch_FillBuffer
.gym
	pop af
	ld hl, wOTPartyCount
	xor a
	ld [hli], a
	dec a
	ld [hl], a
	ld hl, wOTPartyMons
	ld bc, PARTYMON_STRUCT_LENGTH * PARTY_LENGTH
	xor a
	call ByteFill
ELSE
	pop af ; leave ReadTrainerParty: this path builds the whole party
	ld hl, wOTPartyCount
	xor a
	ld [hli], a
	dec a
	ld [hl], a
	ld hl, wOTPartyMons
	ld bc, PARTYMON_STRUCT_LENGTH * PARTY_LENGTH
	xor a
	call ByteFill
	farcall UNCRematch_FillBuffer
ENDC
	ld de, wUNCRematchBuffer
	call TrainerType4
	farcall UNCRematch_FixStats
	jp ComputeTrainerReward

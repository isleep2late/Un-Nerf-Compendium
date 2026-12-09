; ===========================================================================
; UNC REMATCH block (Gen 1), round 7.  Switch: DEF UNC_REMATCH EQU 1
; Sub-switch (lane W1, 2026-12-02): DEF UNC_REMATCH_LIVE EQU 1 = LIVE (default,
; teams generated in the game at battle start); comment it out = POOL (the
; baked teams, exactly the round 7 build).
; (data/maps/unnerf_switches.asm or the tree's switch file). Comment that one
; line out and the ROM is byte-for-byte the build without REMATCH.
;
; After the first Hall of Fame entry ([wNumHoFTeams] != 0) every Gym Leader
; offers a rematch when talked to (Yes/No; No gives the retail text), and the
; Elite Four and the Champion ask the same before their League battle (No =
; retail team). The opponent's team is one of the N generated teams
; (MultiBot/PsyMew team builder, rematch/out/<game>.json) picked with the
; game's Random at battle start; the level comes from the ladder below and the
; leader's count of won rematches. Every win counts (saved, one byte per
; leader) and gives the leader's TM again with the game's own GiveItem; a full
; bag gets the gym's own "no room" text and no item.
;
; The host tree defines before including this file:
;   UNC_RM_BANK     bank of the main code and data (a free bank)
;   UNC_RM_WRAM     first of 16 unused saved WRAM bytes
;   UNC_RM_L255_BANK / UNC_RM_L255_ADDR / UNC_RM_L255_SIG (9 bytes, macro)
;                   where LEVEL255 puts its CalcLevelFromExperience jump
; and the per-tree leader table (unc_rematch_leaders.inc).
; ===========================================================================

; ---- editable table: the level ladder and the number of teams -------------
; index = the leader's count of won rematches (0 = first rematch), capped at
; the last entry. Values above 100 apply only when the LEVEL255 block is in the
; ROM (detected at run time by its own bytes); without it every round is 100.
DEF UNC_RM_LADDER_LEN EQU 7
MACRO unc_rm_ladder
	db 100, 100, 150, 200, 250, 255, 255
ENDM
; N: how many of the generated teams per leader are used (1..UNC_RM_JSON_TEAMS)
DEF UNC_RM_TEAMS EQU 8
; trainer AI move-choice modifiers used in every rematch battle (1, 2 and 3:
; the strongest set the Gen 1 engine has; Lorelei's retail entry)
MACRO unc_rm_ai_mods
	db 1, 2, 3, 0
ENDM
; ---------------------------------------------------------------------------

DEF wUncRematchLeader EQU UNC_RM_WRAM + 0  ; leader index + 1 asked for (talk)
DEF wUncRematchActive EQU UNC_RM_WRAM + 1  ; leader index + 1 in this battle
DEF wUncRematchScratch EQU UNC_RM_WRAM + 2 ; 9 bytes (LEVEL255 check, crit species)
EXPORT wUncRematchScratch
DEF wUncRematchCounts EQU UNC_RM_WRAM + 11 ; one byte per leader: won rematches
DEF UNC_RM_NUM_LEADERS EQU 13
ASSERT UNC_RM_NUM_LEADERS + 11 <= 24

DEF UNC_RM_MON_SIZE EQU 8
DEF UNC_RM_TEAM_SIZE EQU 6 * UNC_RM_MON_SIZE

; leader kinds
DEF UNC_RM_GYM EQU 0
DEF UNC_RM_LEAGUE EQU 1

; leader table row (12 bytes):
;   opp, gym number (0 = League), TM item (0 = none),
;   ask-condition: address (0 = always ask), mask, value: ask only when
;   ([address] & mask) == value  (League: not beaten in this run / the
;   Champion's ready-to-battle script),
;   bank of the two texts, received text, no-room text (the gym's own texts)
MACRO unc_rm_leader
	db \1, \2, \3
	dw \4
	db \5, \6
IF STRCMP("\7", "0") == 0
	db 0
ELSE
	db BANK(\7)
ENDC
	dw \7, \8
ENDM
DEF UNC_RM_ROW EQU 12


SECTION "UNC Rematch Main", ROMX[UNC_RM_MAIN_ADDR], BANK[UNC_RM_BANK]

UncRematchLadder:
	unc_rm_ladder

; e = leader index. Called from the leader's text stub (map bank) by farcall.
; Returns carry when a Gym Leader battle was started (the stub then ends the
; text); no carry = run the leader's own text.
UncRematchOffer::
	ld a, [wNumHoFTeams]
	and a
	ret z
	push de ; e = leader index
	call UncRematchRow
	inc hl
	ld a, [hli] ; gym number (0 = League)
	push af
	inc hl ; TM
	ld a, [hli]
	ld c, a
	ld a, [hli]
	ld b, a
	or c
	jr z, .ask
	ld a, [bc]
	and [hl]
	inc hl
	cp [hl]
	jr z, .ask
	pop af ; not the moment to ask (League member beaten, or after the battle)
	pop de
	and a
	ret
.ask
	ld hl, UncRematchAskText
	call PrintText
	call YesNoChoice
	pop af
	pop de
	ld d, a ; d = gym number, e = leader index
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .no
	ld a, e
	inc a
	ld [wUncRematchLeader], a
	ld a, d
	and a
	ret z ; League member: its own text starts the battle (no carry)
	ld [wGymLeaderNo], a
	ld hl, wStatusFlags3
	set BIT_TALKED_TO_TRAINER, [hl]
	set BIT_PRINT_END_BATTLE_TEXT, [hl]
	ld hl, UncRematchWinText
	ld de, UncRematchWinText
	call SaveEndBattleTextPointers
	ldh a, [hSpriteIndex]
	ld [wSpriteIndex], a
	call EngageMapTrainer
	call InitBattleEnemyParameters
	xor a
	ldh [hJoyHeld], a
	scf
	ret
.no
	xor a
	ld [wUncRematchLeader], a
	ret ; no carry (xor a)

; hl = leader row of index e
UncRematchRow:
	ld hl, UncRematchLeaders
	ld a, e
	and a
	ret z
	ld bc, UNC_RM_ROW
.loop
	add hl, bc
	dec a
	jr nz, .loop
	ret

; Called from ReadTrainer (not in link battles). Builds the party and returns
; carry when this battle is the rematch that was asked for.
UncRematchBuildParty::
	ld a, [wUncRematchLeader]
	ld b, a
	xor a
	ld [wUncRematchLeader], a
	ld [wUncRematchActive], a
	ld a, b
	and a
IF DEF(UNC_GYMTEAMS)
	jp z, UncGymTeamParty
ELSE
	ret z
ENDC
	dec a
	ld e, a
	call UncRematchRow
	ld a, [wCurOpponent]
	cp [hl]
	jr z, .match
	and a
	ret
.match
	ld a, e
	inc a
	ld [wUncRematchActive], a
; level from the ladder
	ld hl, wUncRematchCounts
	ld d, 0
	add hl, de
	ld a, [hl]
	cp UNC_RM_LADDER_LEN - 1
	jr c, .idx
	ld a, UNC_RM_LADDER_LEN - 1
.idx
	ld c, a
	ld b, 0
	ld hl, UncRematchLadder
	add hl, bc
	ld a, [hl]
	cp 101
	jr c, .setLevel
	push de
	push af
	call UncRematchHasLevel255
	pop bc
	pop de
	ld a, 100
	jr nc, .setLevel
	ld a, b
.setLevel
	ld [wCurEnemyLevel], a
IF DEF(UNC_REMATCH_LIVE)
	jp UncRematchLiveParty
ELSE
; team = Random mod N
	push de
	call Random
.mod
	cp UNC_RM_TEAMS
	jr c, .modDone
	sub UNC_RM_TEAMS
	jr .mod
.modDone
	pop de
	push af
	ld hl, UncRematchTeamPointers
	add hl, de
	add hl, de
	ld a, [hli]
	ld h, [hl]
	ld l, a
	pop af
	ld bc, UNC_RM_TEAM_SIZE
	call AddNTimes ; hl = team
; empty party
	push hl
	ld hl, wEnemyPartyCount
	xor a
	ld [hli], a
	dec a
	ld [hl], a
	pop hl
	ld b, 6
.monLoop
	push bc
	push hl
	ld a, [hl]
	ld [wCurPartySpecies], a
	ld a, ENEMY_PARTY_DATA
	ld [wMonDataLocation], a
	call AddPartyMon
	pop hl
	push hl
	call UncRematchFixPartyMon
	pop hl
	ld bc, UNC_RM_MON_SIZE
	add hl, bc
	pop bc
	dec b
	jr nz, .monLoop
	scf
	ret
ENDC

IF DEF(UNC_REMATCH_LIVE)
; ---- LIVE (default): the team is generated now, at battle start, by the
; on-the-fly generator (rematch/livegen, livegen.asm as instance LGR, same bank
; as its table UncRematchLGTable), seeded with four bytes of the game's Random.
; Request: the leader's theme and partner type, 6 members, Gen 1 disguises on,
; the ladder level. The members are turned into the same 8-byte rows the POOL
; tables hold (sprite species, 2 types, 4 moves, base) in wUncLGTeam, then the
; same party build runs. The RAM lies over wOverworldMap (the map is rebuilt by
; EnterMap after every battle; wTempPic shares that RAM in battle).
; e = leader index; wCurEnemyLevel is set.
UncRematchLiveParty:
	ld hl, wUncLGReq
	ld b, 36
	xor a
.clr
	ld [hli], a
	dec b
	jr nz, .clr
	ld hl, UncRematchLiveThemes
	ld d, 0
	add hl, de
	add hl, de
	ld a, [hli]
	ld [wUncLGReq + 1], a ; theme (game type id, $ff mixed)
	ld a, [hl]
	ld [wUncLGReq + 2], a ; partner type
	ld a, 6
	ld [wUncLGReq + 3], a ; size
	ld a, 1
	ld [wUncLGReq + 4], a ; flags: Gen 1 disguises
	ld a, [wCurEnemyLevel]
	ld [wUncLGReq + 5], a ; level for the disguise stats
	ld hl, wUncLGReq + 8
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
	ld hl, UncRematchLGTable
	ld de, wUncLGReq
	call LGR_LG_Generate
	and a
	jr z, .fail
	cp 7
	jr c, .ok
.fail
	xor a
	ld [wUncRematchActive], a
	ret ; no carry: the retail party
.ok
	ld [wUncLGCount], a
	ld c, a
	ld hl, LGR_wLGOut
	ld de, wUncLGTeam
.conv
	push bc
	push hl
	ld a, [hl] ; species shown (low byte)
	ld [de], a
	inc de
	ld bc, 4
	add hl, bc
	ld a, [hli] ; type 1
	ld [de], a
	inc de
	ld a, [hli] ; type 2
	ld [de], a
	inc de
	ld b, 4
.mv
	ld a, [hli] ; move (low byte)
	inc hl
	ld [de], a
	inc de
	dec b
	jr nz, .mv
	pop hl
	push hl
	ld bc, 23
	add hl, bc
	ld a, [hl] ; member flags
	pop hl
	push hl
	and 1
	jr z, .real
	inc hl
	inc hl
	ld a, [hl] ; base species (Mewtwo/Mew) of a disguise
.real
	ld [de], a
	inc de
	pop hl
	ld bc, 40
	add hl, bc
	pop bc
	dec c
	jr nz, .conv
; empty party
	ld hl, wEnemyPartyCount
	xor a
	ld [hli], a
	dec a
	ld [hl], a
	ld hl, wUncLGTeam
	ld a, [wUncLGCount]
	ld b, a
.monLoop
	push bc
	push hl
	ld a, [hl]
	ld [wCurPartySpecies], a
	ld a, ENEMY_PARTY_DATA
	ld [wMonDataLocation], a
	call AddPartyMon
	pop hl
	push hl
	call UncRematchLiveFixMon
	pop hl
	ld bc, UNC_RM_MON_SIZE
	add hl, bc
	pop bc
	dec b
	jr nz, .monLoop
	scf
	ret

UncRematchLiveFixMon:
	ld a, [wEnemyPartyCount]
	dec a
	push hl
	ld hl, wEnemyMon1
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld d, h
	ld e, l ; de = party struct
	pop hl
	inc hl ; hl = type 1 in the member data
	push de
	ld a, e
	add MON_TYPE1
	ld e, a
	jr nc, .lnc1
	inc d
.lnc1
	ld bc, 2
	call CopyData ; types; de = catch rate byte, hl = move 1
	push hl
	ld bc, NUM_MOVES
	add hl, bc
	ld a, [hl] ; base species (0 = real species)
	pop hl
	ld [de], a ; the catch rate byte marks a disguise (enemy party only)
	inc de
	ld bc, NUM_MOVES
	call CopyData ; moves
	ld a, [hl]
	pop de ; party struct
	push af
	push de
	ld hl, MON_PP - 1
	add hl, de
	push hl
	ld hl, MON_MOVES
	add hl, de
	pop de
	predef LoadMovePPs
	pop de
; Stat Exp 65535 in every stat, then DVs 15/15/15/15 (adjacent in the struct)
	ld hl, MON_HP_EXP
	add hl, de
	ld a, $ff
	ld b, NUM_STATS * 2 + 2
.lfill
	ld [hli], a
	dec b
	jr nz, .lfill
; stats from the species (or the disguise base) header, with stat exp
	pop af
	and a
	jr nz, .lheader
	ld hl, MON_SPECIES
	add hl, de
	ld a, [hl]
.lheader
	ld [wCurSpecies], a
	push de
	call GetMonHeader
	pop de
	push de
	call UncLGStats
	pop de
	ld hl, MON_MAXHP
	add hl, de
	ld a, [hli]
	ld b, [hl]
	ld hl, MON_HP
	add hl, de
	ld [hli], a
	ld [hl], b
	ret


; LIVE: the five stats of the party struct at de from the header just loaded
; (wMonHBaseStats), with DVs 15 and Stat Exp 65535 (sqrt term 63), the Gen 1
; formula of CalcStat and its 999 cap; computed directly because CalcStat's
; square-root loop with Stat Exp 65535 costs about 0.8 s per member here.
UncLGStats:
	ld hl, MON_MAXHP
	add hl, de
	push hl
	ld hl, wMonHBaseStats
	xor a
	ld [wUncLGStatI], a
.stat
	ld a, [hli]
	push hl
	ld l, a
	ld h, 0
	ld bc, 15
	add hl, bc
	add hl, hl
	ld bc, 63
	add hl, bc
	ld a, [wCurEnemyLevel]
	call UncLGMul8
	call UncLGDiv100
	ld a, [wUncLGStatI]
	and a
	ld bc, 5
	jr nz, .add
	ld a, [wCurEnemyLevel]
	add 10
	ld c, a
	ld a, 0
	adc 0
	ld b, a
.add
	add hl, bc
	ld a, h
	cp HIGH(999)
	jr c, .ok
	jr nz, .cap
	ld a, l
	cp LOW(999) + 1
	jr c, .ok
.cap
	ld hl, 999
.ok
	ld b, h
	ld c, l
	pop hl
	pop de
	ld a, b
	ld [de], a
	inc de
	ld a, c
	ld [de], a
	inc de
	push de
	ld a, [wUncLGStatI]
	inc a
	ld [wUncLGStatI], a
	cp 5
	jr nz, .stat
	pop de
	ret

; hl = x, a = multiplier -> c:h:l = x * a (24-bit)
UncLGMul8:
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
UncLGDiv100:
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

; theme and partner type per leader (order of UncRematchLeaders; game type ids,
; $ff = none / mixed): rematch/rosters.py GEN1
UncRematchLiveThemes:
	db $05, $04 ; Brock: Rock, Ground
	db $15, $ff ; Misty: Water
	db $17, $ff ; Lt. Surge: Electric
	db $16, $03 ; Erika: Grass, Poison
	db $03, $ff ; Koga: Poison
	db $18, $ff ; Sabrina: Psychic
	db $14, $ff ; Blaine: Fire
	db $04, $05 ; Giovanni: Ground, Rock
	db $19, $15 ; Lorelei: Ice, Water
	db $01, $05 ; Bruno: Fighting, Rock
	db $08, $03 ; Agatha: Ghost, Poison
	db $1a, $02 ; Lance: Dragon, Flying
	db $ff, $ff ; Champion: mixed
ASSERT UNC_RM_NUM_LEADERS == 13

; the generator (instance LGR of rematch/livegen/livegen.asm) and its table
INCLUDE "engine/unc_livegen_lgr.inc"
DEF wUncLGReq EQU _RS
DEF wUncLGCount EQU wUncLGReq + 36
DEF wUncLGTeam EQU wUncLGCount + 1
DEF wUncLGStatI EQU wUncLGTeam + 6 * UNC_RM_MON_SIZE
ASSERT wUncLGStatI + 1 <= UNC_LG_WRAM + UNC_LG_WRAM_SIZE
UncRematchLGTable:
	INCLUDE "data/unc_livegen_table.inc"
ENDC

; hl = team member data; the member was just added as the last enemy party mon
UncRematchFixPartyMon:
	ld a, [wEnemyPartyCount]
	dec a
	push hl
	ld hl, wEnemyMon1
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld d, h
	ld e, l ; de = party struct
	pop hl
	inc hl ; hl = type 1 in the member data
	push de
	ld a, e
	add MON_TYPE1
	ld e, a
	jr nc, .nc1
	inc d
.nc1
	ld bc, 2
	call CopyData ; types; de = catch rate byte, hl = move 1
	push hl
	ld bc, NUM_MOVES
	add hl, bc
	ld a, [hl] ; base species (0 = real species)
	pop hl
	ld [de], a ; the catch rate byte marks a disguise (enemy party only)
	inc de
	ld bc, NUM_MOVES
	call CopyData ; moves
	ld a, [hl]
	pop de ; party struct
	push af
	push de
	ld hl, MON_PP - 1
	add hl, de
	push hl
	ld hl, MON_MOVES
	add hl, de
	pop de
	predef LoadMovePPs
	pop de
; Stat Exp 65535 in every stat, then DVs 15/15/15/15 (adjacent in the struct)
	ld hl, MON_HP_EXP
	add hl, de
	ld a, $ff
	ld b, NUM_STATS * 2 + 2
.fill
	ld [hli], a
	dec b
	jr nz, .fill
; stats from the species (or the disguise base) header, with stat exp
	pop af
	and a
	jr nz, .header
	ld hl, MON_SPECIES
	add hl, de
	ld a, [hl]
.header
	ld [wCurSpecies], a
	push de
	call GetMonHeader
	pop de
	push de
	ld hl, MON_HP_EXP - 1
	add hl, de
	push hl
	ld hl, MON_MAXHP
	add hl, de
	ld d, h
	ld e, l
	pop hl
	ld b, 1
	call CalcStats
	pop de
	ld hl, MON_MAXHP
	add hl, de
	ld a, [hli]
	ld b, [hl]
	ld hl, MON_HP
	add hl, de
	ld [hli], a
	ld [hl], b
	ret

; carry if the LEVEL255 block is in this ROM (its CalcLevelFromExperience jump)
UncRematchHasLevel255:
	ld a, UNC_RM_L255_BANK
	ld hl, UNC_RM_L255_ADDR
	ld de, wUncRematchScratch
	ld bc, 9
	call FarCopyData
	ld hl, wUncRematchScratch
	ld de, UncRematchL255Sig
	ld c, 9
.cmp
	ld a, [de]
	cp [hl]
	jr nz, .no
	inc hl
	inc de
	dec c
	jr nz, .cmp
	scf
	ret
.no
	and a
	ret

UncRematchL255Sig:
	UNC_RM_L255_SIG

; Called at the end of LoadEnemyMonData: the rematch mon keeps the stats,
; DVs and types of its party struct; a disguise also takes the base species'
; base stats, catch rate and base exp (experience uses them).
UncRematchFixEnemyMon::
	ld a, [wUncRematchActive]
	and a
	ret z
	ld a, [wIsInBattle]
	cp TRAINER_BATTLE
	ret nz
	ld a, [wEnemyMonPartyPos]
	ld hl, wEnemyMon1
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	push hl
	ld bc, MON_MAXHP
	add hl, bc
	ld de, wEnemyMonMaxHP
	ld bc, NUM_STATS * 2
	call CopyData
	ld a, $ff
	ld hl, wEnemyMonDVs
	ld [hli], a
	ld [hl], a
	pop hl
	push hl
	ld bc, MON_TYPE1
	add hl, bc
	ld a, [hli]
	ld [wEnemyMonType1], a
	ld a, [hli]
	ld [wEnemyMonType2], a
	ld a, [hl] ; base species
	pop hl
	and a
	ret z
	ld [wCurSpecies], a
	call GetMonHeader
	ld hl, wMonHBaseStats
	ld de, wEnemyMonBaseStats
	ld bc, NUM_STATS
	call CopyData
	ld hl, wMonHCatchRate
	ld bc, 2 ; catch rate, base exp
	call CopyData
	ld a, [wEnemyMonSpecies2]
	ld [wCurSpecies], a
	jp GetMonHeader

; Called after the win (TrainerBattleVictory): count the win, give the TM.
UncRematchVictory::
	ld a, [wUncRematchActive]
	and a
	ret z
	dec a
	ld e, a
	xor a
	ld [wUncRematchActive], a
	ld [wUncRematchLeader], a
	ld hl, wUncRematchCounts
	ld d, 0
	add hl, de
	ld a, [hl]
	inc a
	jr z, .counted
	ld [hl], a
.counted
	call UncRematchRow
	inc hl
	inc hl
	ld a, [hli] ; TM item
	and a
	ret z
	ld bc, 4 ; ask-condition
	add hl, bc
	push hl
	ld b, a
	ld c, 1
	call GiveItem ; the game's own give routine: adds, or no carry when full
	pop hl
	ld a, [hli] ; text bank (flags kept from GiveItem)
	jr nc, .full
	ld e, [hl]
	inc hl
	ld d, [hl]
	ld h, d
	ld l, e
	jp UncRematchPrintFar
.full
	inc hl
	inc hl
	ld e, [hl]
	inc hl
	ld d, [hl]
	ld h, d
	ld l, e
	call UncRematchPrintFar ; the gym's own "no room" text
	ld c, 90
	jp DelayFrames

; a = bank, hl = text: print a text that may sit in another bank
UncRematchPrintFar:
	ld b, a
	ldh a, [hLoadedROMBank]
	cp b
	jp z, PrintText
IF DEF(UNC_RM_HOME_FARPRINT)
	ld a, b
	jp UncRematchFarPrintHome
ELSE
	ret
ENDC

; Battle-bank entry for trees whose battle hooks go through one small
; dispatcher (e = 0: end of LoadEnemyMonData, 1: win, 2: critical hit test).
; Returns hl as the hooked instruction would have set it.
UncRematchBattleDispatch::
	ld a, e
	and a
	jr nz, .notMon
	call UncRematchFixEnemyMon
	ld hl, wEnemyMonLevel
	ret
.notMon
	dec a
	jr nz, .crit
	call UncRematchVictory
	ld hl, MoneyForWinningText
	ret
.crit
	ld a, [wUncRematchScratch]
	call UncRematchCritSpecies
	ld [wCurSpecies], a
	ret

; a = species for the critical hit test; a disguise uses its base species'
; base Speed (Hackmons Cove's Gen 1 pure hackmons rule). Returns a.
UncRematchCritSpecies:
	ld b, a
	ldh a, [hWhoseTurn]
	and a
	jr z, .keep
	ld a, [wUncRematchActive]
	and a
	jr z, .keep
	ld a, [wIsInBattle]
	cp TRAINER_BATTLE
	jr nz, .keep
	ld a, [wLinkState]
	and a
	jr nz, .keep
	ld a, [wEnemyMonPartyPos]
	ld hl, wEnemyMon1CatchRate
	push bc
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	pop bc
	ld a, [hl]
	and a
	ret nz
.keep
	ld a, b
	ret

; the tree file follows with the texts, UncRematchLeaders, the teams and the stubs

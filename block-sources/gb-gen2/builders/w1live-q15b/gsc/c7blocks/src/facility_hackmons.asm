; =====================================================================
; UNC FACILITYHACKMONS block, Crystal Battle Tower (is2l v1.0.4, lane
; D2-gen2). UNTESTED DRAFT. Switch: DEF UNC_FACILITYHACKMONS EQU 1.
; The tower's three opponent Pokemon are drawn from the generated hackmons
; pool (rematch/out/crystal.facility.json, 300 sets) instead of
; BattleTowerMons: index = Random % pool size (re-drawn on a species
; already in the team), DVs 15, Stat Exp 65535, happiness 255, PP from
; the move table, level = the chosen level group (FACILITY255 then lifts
; it to 255 when that block and LEVEL255 are in). Un-Nerf's lifted
; species/item clauses stay lifted (rules.asm is not touched).
; =====================================================================

SECTION "UNC Facility Hackmons", ROMX[$4000], BANK[$7a]

DEF UNC_BTH_MON_BYTES EQU 6

; de = wBT_OTMon1 (WRAM bank of wBT_OTTrainer active). Returns de past the 3 mons.
UNCBTH_LoadMons:
	ld a, [wBTChoiceOfLvlGroup]
	ld b, a
	add a
	add a
	add b
	add a
	ld b, a ; level = group * 10
	ld c, BATTLETOWER_PARTY_LENGTH
.mon
	push bc
	push de
.pick
	call UNCBTH_Random
	ld b, a
	ld a, [wBT_OTMon1]
	cp b
	jr z, .pick
	ld a, [wBT_OTMon2]
	cp b
	jr z, .pick
	ld a, [wBT_OTMon3]
	cp b
	jr z, .pick
	pop de
	pop bc
	push bc
	push de
	ld a, BANK(wOTPartyMons)
	ldh [rWBK], a
	ld a, b
	call UNCBTH_Build
	pop de
	ld hl, wOTPartyMon1
	ld c, PARTYMON_STRUCT_LENGTH
	call UNCBTH_CopyOut
	ld hl, wStringBuffer1
	ld c, MON_NAME_LENGTH
	call UNCBTH_CopyOut
	pop bc
	dec c
	jr nz, .mon
	ret

; hl (WRAM bank 1) -> de (tower bank), c bytes; leaves the tower bank active
UNCBTH_CopyOut:
	ld a, BANK(wOTPartyMons)
	ldh [rWBK], a
	ld b, [hl]
	inc hl
	ld a, BANK(wBT_OTTrainer)
	ldh [rWBK], a
	ld a, b
	ld [de], a
	inc de
	dec c
	jr nz, UNCBTH_CopyOut
	ret

; hl = random pool entry, a = its species
UNCBTH_Random:
	call Random
	ld l, a
	ldh a, [hRandomAdd]
	and 1
	ld h, a
	ld a, h
	cp HIGH(UNC_BTH_POOL_SIZE)
	jr c, .ok
	jr nz, UNCBTH_Random
	ld a, l
	cp LOW(UNC_BTH_POOL_SIZE)
	jr nc, UNCBTH_Random
.ok
	ld d, h
	ld e, l
	add hl, hl
	add hl, de
	add hl, hl
	ld de, UNCBTHPool
	add hl, de
	ld a, [hl]
	ret

; a = level, hl = pool entry; builds wOTPartyMon1 and the name in wStringBuffer1 (WRAM bank 1 active)
UNCBTH_Build:
	push af
	push hl
	ld hl, wOTPartyMon1
	ld bc, PARTYMON_STRUCT_LENGTH
	xor a
	call ByteFill
	pop hl
	ld de, wOTPartyMon1
	ld bc, UNC_BTH_MON_BYTES
	call CopyBytes
	ld hl, wOTPartyMon1 + MON_STAT_EXP
	ld a, $ff
	ld b, NUM_EXP_STATS * 2 + 2 ; Stat Exp, then the two DV bytes
.ff
	ld [hli], a
	dec b
	jr nz, .ff
	ld hl, wOTPartyMon1 + MON_MOVES
	ld de, wOTPartyMon1 + MON_PP
	ld b, NUM_MOVES
.pp
	ld a, [hli]
	and a
	jr z, .pp_next
	push hl
	push bc
	dec a
	ld hl, Moves + MOVE_PP
	ld bc, MOVE_LENGTH
	call AddNTimes
	ld a, BANK(Moves)
	call GetFarByte
	pop bc
	pop hl
.pp_next
	ld [de], a
	inc de
	dec b
	jr nz, .pp
	ld a, 255
	ld [wOTPartyMon1 + MON_HAPPINESS], a
	pop af
	ld [wOTPartyMon1 + MON_LEVEL], a
	ld [wCurPartyLevel], a
	ld a, [wOTPartyMon1 + MON_SPECIES]
	ld [wCurSpecies], a
	call GetBaseData
	ld de, wOTPartyMon1 + MON_MAXHP
	ld hl, wOTPartyMon1 + MON_STAT_EXP - 1
	ld b, TRUE
	predef CalcMonStats
	ld a, [wOTPartyMon1 + MON_MAXHP]
	ld [wOTPartyMon1 + MON_HP], a
	ld a, [wOTPartyMon1 + MON_MAXHP + 1]
	ld [wOTPartyMon1 + MON_HP + 1], a
	ld a, [wOTPartyMon1 + MON_SPECIES]
	ld [wNamedObjectIndex], a
	jp GetPokemonName

INCLUDE "data/unc/bth_pool.asm"
ASSERT UNC_BTH_POOL_SIZE <= 512


SECTION "UNC Facility Hackmons Hooks 7e", ROMX[$7F00], BANK[$7e]

; LoadOpponentTrainerAndPokemon: replaces call LoadRandomBattleTowerMon
UNCBTHStub::
	farcall UNCBTH_LoadMons
	ret

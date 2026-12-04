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
IF DEF(UNC_FACILITYHACKMONS_LIVE)
	jp UNCBTH_LiveLoadMons
ELSE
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

ENDC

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

IF !DEF(UNC_FACILITYHACKMONS_LIVE)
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

ENDC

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
.copied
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

IF DEF(UNC_FACILITYHACKMONS_LIVE)
; ---- LIVE (default, lane W1): the three sets of each tower trainer are generated
; now by the on-the-fly generator (rematch/livegen, livegen.asm as instance LGF,
; same bank as its table), in facility mode (single sets, no duplicate species,
; no duplicate items), seeded with four bytes of the game's Random. Its RAM is
; WRAM bank 2 free space (the game leaves $d191-$dfff of that bank unused).
; Each set (species, item, moves) is then built by the same code as POOL.
; de = wBT_OTMon1 (WRAM bank of wBT_OTTrainer active). Returns de past the 3 mons.
UNCBTH_LiveLoadMons:
	ldh a, [rWBK]
	push af
	push de
	ld a, BANK(wUNCLGFReq)
	ldh [rWBK], a
	ld hl, wUNCLGFReq
	ld b, 36
	xor a
.clr
	ld [hli], a
	dec b
	jr nz, .clr
	ld a, 1
	ld [wUNCLGFReq + 0], a ; mode: facility single sets
	ld a, $ff
	ld [wUNCLGFReq + 1], a ; mixed
	ld [wUNCLGFReq + 2], a
	ld a, BATTLETOWER_PARTY_LENGTH
	ld [wUNCLGFReq + 3], a
	ld a, 2
	ld [wUNCLGFReq + 4], a ; item clause
	ld hl, wUNCLGFReq + 8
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
	ld hl, UNCBTHLGTable
	ld de, wUNCLGFReq
	call LGF_LG_Generate
	ld [wUNCLGFCount], a
	pop de
	pop af
	ldh [rWBK], a
	ld a, [wBTChoiceOfLvlGroup]
	ld b, a
	add a
	add a
	add b
	add a
	ld b, a ; level = group * 10
	ld c, 0
.mon
	push bc
	push de
	ld a, BANK(wOTPartyMons)
	ldh [rWBK], a
	ld a, b
	call UNCBTH_LiveBuild
	pop de
	ld hl, wOTPartyMon1
	ld c, PARTYMON_STRUCT_LENGTH
	call UNCBTH_CopyOut
	ld hl, wStringBuffer1
	ld c, MON_NAME_LENGTH
	call UNCBTH_CopyOut
	pop bc
	inc c
	ld a, c
	cp BATTLETOWER_PARTY_LENGTH
	jr nz, .mon
	ret

; a = level, c = set index; WRAM bank 1 active. Copies the generated set's
; species, item and moves into wOTPartyMon1 (reading WRAM bank 2), then the
; POOL build goes on from its copy step.
UNCBTH_LiveBuild:
	push af
	push bc
	ld hl, wOTPartyMon1
	ld bc, PARTYMON_STRUCT_LENGTH
	xor a
	call ByteFill
	pop bc
	ld a, BANK(wUNCLGFCount)
	ldh [rWBK], a
	ld a, [wUNCLGFCount]
	dec a
	cp c
	jr nc, .have
	ld c, a ; fewer sets than slots (not reached): repeat the last one
.have
	ld hl, LGF_wLGOut
	ld a, c
	and a
	jr z, .at
	ld de, 40
.add
	add hl, de
	dec a
	jr nz, .add
.at
	ld de, wOTPartyMon1
	ld bc, UNCBTHLiveFields
.field
	ld a, [bc]
	cp -1
	jr z, .done
	push hl
	add l
	ld l, a
	adc h
	sub l
	ld h, a
	ld a, BANK(LGF_wLGOut)
	ldh [rWBK], a
	ld a, [hl]
	push af
	ld a, BANK(wOTPartyMons)
	ldh [rWBK], a
	pop af
	ld [de], a
	inc de
	inc bc
	pop hl
	jr .field
.done
	ld a, BANK(wOTPartyMons)
	ldh [rWBK], a
	jp UNCBTH_Build.copied ; the level is on the stack, as there

UNCBTHLiveFields: ; member record offsets -> species, item, move 1-4 (MON_SPECIES ... MON_MOVES + 3)
	db 0, 14, 6, 8, 10, 12, -1
	ASSERT MON_ITEM == 1 && MON_MOVES == 2

INCLUDE "engine/unc/livegen_lgf.inc"
UNCBTHLGTable:
	INCBIN "data/unc/livegen_crystal.lgt"

PUSHS
SECTION "UNC LGF Request", WRAMX, BANK[2]
wUNCLGFReq:: ds 36
wUNCLGFCount:: db
POPS
ELSE
INCLUDE "data/unc/bth_pool.asm"
ASSERT UNC_BTH_POOL_SIZE <= 512
ENDC


SECTION "UNC Facility Hackmons Hooks 7e", ROMX[$7F00], BANK[$7e]

; LoadOpponentTrainerAndPokemon: replaces call LoadRandomBattleTowerMon
UNCBTHStub::
	farcall UNCBTH_LoadMons
	ret

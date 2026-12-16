DEF POKEMON_TOWER_6F EQU $93
DEF MAROWAK EQU $91
DEF GHOST EQU $08
DEF PARTYMON_STRUCT_LENGTH EQU 44
DEF MON_TYPE2 EQU 6
DEF MON_DVS EQU 27

SECTION "Un-Nerf Marowak TM", ROMX[$4000], BANK[UNC_MT_BANK]

UncGhostHook::
	call UncIsTowerMarowak
	jr nz, .normal
	or 1
	ret
.normal
	ld b, BANK_IsGhostBattle
	ld hl, IsGhostBattle
	jp Bankswitch

UncIsTowerMarowak:
	ld a, [wCurMap]
	cp POKEMON_TOWER_6F
	ret nz
	ld a, [wPokemonTower6FCurScript]
	cp 4
	ret nz
	ld a, [wEnemyMonSpecies2]
	cp MAROWAK
	ret

UncDoneHook::
	call UncMarowakFix
	ld a, [wBattleType]
	and a
	ret nz
	ld hl, wNumBagItems
	inc a
	ld [wItemQuantity], a
	jp RemoveItemFromInventory

UncMarowakFix:
	ld a, [wCapturedMonSpecies]
	cp MAROWAK
	ret nz
	call UncIsTowerMarowak
	ret nz
	ld a, [wPartyCount]
	dec a
	ld hl, wPartyMon1
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	call .match
	jr z, .set
	ld hl, wBoxMon1
	call .match
	ret nz
.set
	ld bc, MON_TYPE2
	add hl, bc
	ld [hl], GHOST
	ld hl, wMarowakEvent
	set MAROWAK_EVENT_BIT, [hl]
	ret
.match
	ld a, [hl]
	cp MAROWAK
	ret nz
	push hl
	ld bc, MON_DVS
	add hl, bc
	ld a, [wEnemyMonDVs]
	cp [hl]
	jr nz, .no
	inc hl
	ld a, [wEnemyMonDVs + 1]
	cp [hl]
.no
	pop hl
	ret

UncPrintTypes::
	ld a, [wPlayerMoveType]
	push af
	ld hl, STATUS_TYPE_COORD
	ld a, [wLoadedMonType1]
	ld [wPlayerMoveType], a
	push hl
	ld a, PREDEF_PrintMoveType
	call Predef
	pop hl
	ld a, [wLoadedMonType1]
	ld b, a
	ld a, [wLoadedMonType2]
	cp b
	jr z, .erase
	ld [wPlayerMoveType], a
	ld bc, TYPE2_SKIP
	add hl, bc
	ld a, PREDEF_PrintMoveType
	call Predef
	jr .done
.erase
	ld a, ERASE_FILL
	ld bc, ERASE_SKIP
	add hl, bc
	ld [hl], a
	inc bc
	add hl, bc
	ld bc, ERASE_LEN
	call FillMemory
.done
	pop af
	ld [wPlayerMoveType], a
	ret

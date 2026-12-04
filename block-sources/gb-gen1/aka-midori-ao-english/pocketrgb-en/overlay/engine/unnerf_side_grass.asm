DEF KIND_MASK EQU $0f
DEF KIND_GRASS EQU 1
DEF KIND_WATER EQU 2
DEF KIND_ANY EQU 3
DEF AREA_ROW_SIZE EQU 7
DEF AREA_KIND EQU 5
DEF AREA_RATE EQU 6
DEF SIDE_GRASS_LEVEL EQU 100
DEF MAX_STAT_EXP_BONUS EQU 255 / 4 * SIDE_GRASS_LEVEL / 100
DEF NUM_SIDE_GRASS_SETS EQU 81
DEF LIST_GLITCH_BIT EQU 7

UnNerfSideGrassBattle::
	call UnNerfTableBattle
	ret nz
	ld a, [wEnemyMonSpecies2]
	call UnNerfFindSideGrassSet
	jr nc, .set
	ld a, [wEnemyMonSpecies2]
	call UnNerfFindGlitch
	ccf
	ret nc
	inc hl
	ld a, [hl]
	ld de, wEnemyMonMoves
	call UnNerfGlitchMoves
	jr .dvs
.set
	ld de, wEnemyMonMoves
	call UnNerfCopyMoves
.dvs
	ld a, [wEnemyBattleStatus3]
	bit TRANSFORMED, a
	jr nz, .gotDVs
	ld a, [wEnemyMonDVs]
	rra
	ld hl, UnNerfMaxDVs
	jr nc, .setDVs
	ld hl, UnNerfShinyDVs
.setDVs
	ld a, [hli]
	ld [wEnemyMonDVs], a
	ld a, [hl]
	ld [wEnemyMonDVs + 1], a
.gotDVs
	ld hl, wEnemyMonHP
	ld de, wEnemyMonMaxHP
	ld b, 0
	call CalcStats
	ld hl, wEnemyMonMaxHP + 1
	ld b, NUM_STATS
.addStatExpBonus
	ld a, [hl]
	add MAX_STAT_EXP_BONUS
	ld [hld], a
	jr nc, .noCarry
	inc [hl]
.noCarry
	inc hl
	inc hl
	inc hl
	dec b
	jr nz, .addStatExpBonus
	ld a, [wEnemyBattleStatus3]
	bit TRANSFORMED, a
	jr nz, .done
	ld a, [wEnemyMonMaxHP]
	ld [wEnemyMonHP], a
	ld a, [wEnemyMonMaxHP + 1]
	ld [wEnemyMonHP + 1], a
.done
	scf
	ret

UnNerfSideGrassCatchMoves::
	call UnNerfTableBattle
	ret nz
	ld a, [wcf91]
	call UnNerfFindSideGrassSet
	jr nc, .set
	ld a, [wcf91]
	call UnNerfFindGlitch
	ccf
	ret nc
	inc hl
	ld a, [hl]
	call UnNerfGlitchMoves
	scf
	ret
.set
	call UnNerfCopyMoves
	scf
	ret

UnNerfCopyMoves:
	ld b, NUM_MOVES
.loop
	ld a, [hli]
	ld [de], a
	inc de
	dec b
	jr nz, .loop
	ret

UnNerfFindSideGrassSet:
	ld b, a
	ld hl, UnNerfSideGrassSets
.loop
	ld a, [hli]
	cp -1
	scf
	ret z
	cp b
	ret z
	inc hl
	inc hl
	inc hl
	inc hl
	jr .loop

UnNerfTableBattle:
	ld a, [wIsInBattle]
	dec a
	jr nz, .no
	ld a, [wCurEnemyLVL]
	cp SIDE_GRASS_LEVEL
	jr nz, .no
	call UnNerfAreaLookupPos
	jr nc, .no
	xor a
	ret
.no
	or 1
	ret

UnNerfAreaLookupPos:
	ld a, [wNumHoFTeams]
	and a
	ret z
	ld hl, UnNerfAreaTable
.row
	ld a, [hl]
	cp $ff
	jr z, .none
	ld b, a
	ld a, [wCurMap]
	cp b
	jr nz, .next
	push hl
	inc hl
	ld a, [wXCoord]
	cp [hl]
	jr c, .pop
	inc hl
	ld c, a
	ld a, [hl]
	cp c
	jr c, .pop
	inc hl
	ld a, [wYCoord]
	cp [hl]
	jr c, .pop
	inc hl
	ld c, a
	ld a, [hl]
	cp c
	jr c, .pop
	pop hl
	scf
	ret
.pop
	pop hl
.next
	ld bc, AREA_ROW_SIZE
	add hl, bc
	jr .row
.none
	and a
	ret

UnNerfAreaLookupTile:
	call UnNerfAreaLookupPos
	ret nc
	push hl
	ld bc, AREA_KIND
	add hl, bc
	ld a, [hl]
	pop hl
	and KIND_MASK
	cp KIND_ANY
	jr z, .yes
	cp KIND_WATER
	ld a, [wTileMap + 9 * SCREEN_WIDTH + 8]
	jr z, .water
	ld c, a
	ld a, [wGrassTile]
	cp c
	jr z, .yes
	and a
	ret
.water
	cp $14
	jr z, .yes
	and a
	ret
.yes
	scf
	ret

UnNerfEncounterRate::
	call UnNerfAreaLookupTile
	jr nc, .native
	ld bc, AREA_RATE
	add hl, bc
	ld a, [hl]
	and a
	jr z, .native
	ld l, a
	scf
	ret
.native
	hlcoord 8, 9
	ld c, [hl]
	ld a, [wGrassTile]
	cp c
	ld a, [wGrassRate]
	jr z, .yes
	ld a, $14
	cp c
	ld a, [wWaterRate]
	jr z, .yes
	and a
	ret
.yes
	ld l, a
	scf
	ret

UnNerfWildHook::
	call UnNerfAreaLookupTile
	jr nc, .repel
	push hl
	ld bc, AREA_KIND
	add hl, bc
	bit LIST_GLITCH_BIT, [hl]
	pop hl
	jp nz, UnNerfGlitchPick
	call Random
	ld l, a
	ld h, 0
	ld d, h
	ld e, l
	add hl, hl
	add hl, de
	add hl, hl
	add hl, hl
	add hl, de
	ldh a, [hRandomSub]
	ld e, a
	add hl, de
	ld de, -NUM_SIDE_GRASS_SETS
.mod
	ld b, h
	ld c, l
	add hl, de
	jr c, .mod
	ld l, c
	ld h, b
	add hl, hl
	add hl, hl
	add hl, bc
	ld bc, UnNerfSideGrassSets
	add hl, bc
	ld a, [hl]
	ld [wcf91], a
	ld [wEnemyMonSpecies2], a
	ld a, SIDE_GRASS_LEVEL
	ld [wCurEnemyLVL], a
.repel
	ld a, [wRepelRemainingSteps]
	and a
	ret z
	ld a, [wPartyMon1Level]
	ld b, a
	ld a, [wCurEnemyLVL]
	cp b
	ret

UnNerfPartyStatExp::
	call UnNerfStatExpValue
	ld b, NUM_STATS * 2
.loop
	inc de
	ld [de], a
	dec b
	jr nz, .loop
	ret

UnNerfBoxStatExp::
	call UnNerfStatExpValue
	ld b, NUM_STATS * 2
.loop
	ld [de], a
	inc de
	dec b
	jr nz, .loop
	ret

UnNerfStatExpValue:
	call UnNerfTableBattle
	ld a, 0
	ret nz
	dec a
	ret

IF UNNERF_R16_SURF
UnNerfR16Surf::
	ld a, [wNumHoFTeams]
	and a
	ret z
	ld a, [wCurMap]
	cp ROUTE_16
	jr nz, .no
	ld a, [wXCoord]
	cp UNNERF_R16_X0
	jr c, .no
	cp UNNERF_R16_X1 + 1
	jr nc, .no
	ld a, [wYCoord]
	cp UNNERF_R16_Y0
	jr c, .no
	cp UNNERF_R16_Y1 + 1
	ret
.no
	and a
	ret
ENDC

UnNerfMapBlocks::
	ld a, [wNumHoFTeams]
	and a
	ret z
	ld hl, sp + 4
	ld a, [hli]
	cp LOW(CheckMapConnections.unNerfConnReturn)
	jr nz, UnNerfMapBlocksApply
	ld a, [hl]
	cp HIGH(CheckMapConnections.unNerfConnReturn)
	jr nz, UnNerfMapBlocksApply
	call UnNerfMapBlocksApply
	jp LoadCurrentMapView

UnNerfMapBlocksApply:
	ld a, [wCurMap]
	ld c, a
	ld hl, UnNerfBlockEdits
.map
	ld a, [hli]
	cp $ff
	ret z
	ld b, [hl]
	inc hl
	cp c
	jr z, .apply
	ld a, b
	add a
	add b
	ld e, a
	ld d, 0
	add hl, de
	jr .map
.apply
	ld a, [hli]
	ld e, a
	ld a, [hli]
	ld d, a
	ld a, [hli]
	ld [de], a
	dec b
	jr nz, .apply
	ret

INCLUDE "engine/unnerf_postgame_tables.asm"

UnNerfMaxDVs:
	db $ff, $ff

UnNerfShinyDVs:
	db $fa, $aa

UnNerfSideGrassSets:
INCLUDE "engine/unnerf_side_grass_sets.asm"
UnNerfSideGrassSetsEnd:
	ASSERT UnNerfSideGrassSetsEnd - UnNerfSideGrassSets == NUM_SIDE_GRASS_SETS * 5 + 1

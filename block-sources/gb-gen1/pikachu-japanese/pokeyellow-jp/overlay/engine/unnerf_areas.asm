UnNerfMapBlocks::
	callfar UnNerfLabBallSprite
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
	cp -1
	jr z, .warps
	cp c
	ld a, [hli]
	ld b, a
	jr z, .edit
	add a
	add b
	add l
	ld l, a
	jr nc, .map
	inc h
	jr .map
.edit
	ld a, [hli]
	ld e, a
	ld a, [hli]
	ld d, a
	ld a, [hli]
	ld [de], a
	dec b
	jr nz, .edit
.warps
	ld hl, UnNerfExtraWarps
.warpMap
	ld a, [hli]
	cp -1
	ret z
	cp c
	ld a, [hli]
	ld b, a
	jr z, .warpFound
	add a
	add a
	inc a
	add l
	ld l, a
	jr nc, .warpMap
	inc h
	jr .warpMap
.warpFound
	ld a, [hli]
	ld [wNumberOfWarps], a
	sub b
	add a
	add a
	ld e, a
	ld d, 0
	push hl
	ld hl, wWarpEntries
	add hl, de
	ld d, h
	ld e, l
	pop hl
	ld a, b
	add a
	add a
	ld b, a
.warpCopy
	ld a, [hli]
	ld [de], a
	inc de
	dec b
	jr nz, .warpCopy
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

UnNerfAreaLookupPos::
	ld a, [wNumHoFTeams]
	and a
	ret z
	ld hl, UnNerfAreas - UNNERF_AREA_ROW
.next
	ld de, UNNERF_AREA_ROW
	add hl, de
	ld a, [hl]
	cp -1
	ret z
	ld a, [wCurMap]
	cp [hl]
	jr nz, .next
	push hl
	inc hl
	ld a, [wXCoord]
	call .range
	jr c, .no
	ld a, [wYCoord]
	call .range
	jr c, .no
	pop hl
	scf
	ret
.no
	pop hl
	jr .next

.range
	cp [hl]
	inc hl
	jr c, .out
	ld e, a
	ld a, [hli]
	cp e
	ret
.out
	inc hl
	scf
	ret

UnNerfAreaLookupTile::
	call UnNerfAreaLookupPos
	ret nc
	push hl
	ld de, UNNERF_AREA_KIND
	add hl, de
	ld a, [hl]
	pop hl
	and UNNERF_KIND_MASK
	jr z, .yes
	ld e, a
	lda_coord 8, 9
	ld d, a
	ld a, e
	cp UNNERF_KIND_WATER
	ld a, UNNERF_WATER_TILE
	jr z, .compare
	ld a, [wGrassTile]
.compare
	cp d
	jr nz, .no
.yes
	scf
	ret
.no
	and a
	ret

UnNerfTableBattle::
	ld a, [wIsInBattle]
	dec a
	ret nz
	ld a, [wCurEnemyLevel]
	cp UNNERF_BAY_LEVEL
	ret nz
	push de
	call UnNerfAreaLookupPos
	pop de
	sbc a
	inc a
	ret

UnNerfEncounterRate::
	push de
	call UnNerfAreaLookupTile
	pop de
	jr nc, .native
	ld bc, UNNERF_AREA_RATE
	add hl, bc
	ld l, [hl]
	scf
	ret
.native
	lda_coord 8, 9
	ld c, a
	ld a, [wGrassTile]
	cp c
	ld a, [wGrassRate]
	jr z, .rate
	ld a, UNNERF_WATER_TILE
	cp c
	ld a, [wWaterRate]
	jr z, .rate
	and a
	ret
.rate
	ld l, a
	scf
	ret

UnNerfBlockEdits:
	unnerf_map_blocks ROUTE_1, 15
	unnerf_block  1,  6, $6e, $0f
	unnerf_block  0,  7, $0a, $13
	unnerf_block  1,  7, $4d, $0b
	unnerf_block  0,  8, $0a, $13
	unnerf_block  1,  8, $4d, $0b
	unnerf_block  1,  9, $4d, $13
	unnerf_block  2,  0, $52, $0a
	unnerf_block  3,  0, $52, $0a
	unnerf_block  7,  0, $52, $0a
	unnerf_block  8,  0, $52, $0a
	unnerf_strip  0,  0, $77, $31
	unnerf_strip 13,  0, $77, $31
	unnerf_strip  3,  2, $0a, $0f
	unnerf_strip  4,  2, $4d, $0f
	unnerf_strip 12,  2, $4e, $0f
	unnerf_map_blocks LANCES_ROOM, 8
	unnerf_block 10,  4, $03, $4b
	unnerf_block 10,  5, $03, $4b
	unnerf_block 10,  6, $03, $4b
	unnerf_block 11,  4, $03, $4c
	unnerf_block 11,  5, $03, $4c
	unnerf_block 11,  6, $03, $4c
	unnerf_block 10,  7, $01, $5b
	unnerf_block 11,  7, $01, $55
	unnerf_map_blocks ROUTE_25, 2
	unnerf_block 22,  6, $52, $0a
	unnerf_strip  0, 14, $4d, $53
	unnerf_map_blocks ROUTE_6, 5
	unnerf_block  1, 14, $63, $51
	unnerf_strip 13, 21, $31, $51
	unnerf_strip 14, 21, $31, $51
	unnerf_strip 15, 21, $31, $51
	unnerf_strip 13, 22, $77, $08
	unnerf_map_blocks FUCHSIA_CITY, 1
	unnerf_block  6,  8, $6d, $4c
	unnerf_map_blocks ROUTE_12, 2
	unnerf_block  9,  2, $43, $19
	unnerf_block  9,  3, $6b, $19
	unnerf_map_blocks ROUTE_24, 3
	unnerf_block  7, 11, $4d, $53
	unnerf_block  8, 17, $43, $6b
	unnerf_block  9, 17, $43, $6b
	unnerf_map_blocks ROUTE_2, 13
	unnerf_block  3,  7, $52, $0a
	unnerf_block  1,  9, $1a, $0a
	unnerf_block  1,  5, $6d, $40
	unnerf_block  3, 21, $52, $0a
	unnerf_block  0, 21, $52, $0a
	unnerf_strip  0,  1, $51, $0a
	unnerf_strip  0,  2, $0a, $52
	unnerf_strip  1,  2, $0a, $52
	unnerf_strip  2,  2, $0a, $52
	unnerf_strip  3,  2, $0a, $52
	unnerf_strip 13,  2, $0a, $77
	unnerf_strip 14,  2, $0a, $77
	unnerf_strip 15,  2, $0a, $77
	unnerf_map_blocks SS_ANNE_B1F, 1
	unnerf_block 13,  1, $05, $19
	unnerf_map_blocks ROUTE_13, 19
	unnerf_block  2,  8, $1f, $6b
	unnerf_block  3,  8, $1f, $6b
	unnerf_block  4,  8, $1f, $6b
	unnerf_block  5,  8, $1f, $6b
	unnerf_block  6,  8, $1f, $6b
	unnerf_block  7,  8, $1f, $6b
	unnerf_block  8,  8, $1f, $6b
	unnerf_block  9,  8, $43, $6b
	unnerf_block 10,  8, $43, $6b
	unnerf_block 11,  8, $43, $6b
	unnerf_block 12,  8, $43, $6b
	unnerf_block 13,  8, $43, $6b
	unnerf_block 14,  8, $43, $6b
	unnerf_block 15,  8, $43, $6b
	unnerf_block 16,  8, $43, $6b
	unnerf_block 17,  8, $19, $15
	unnerf_block 12,  6, $77, $08
	unnerf_strip  2, 13, $1f, $19
	unnerf_strip  2, 14, $43, $19
	unnerf_map_blocks ROUTE_14, 18
	unnerf_block  9, 10, $1f, $19
	unnerf_block  9, 11, $43, $19
	unnerf_block  9, 12, $43, $19
	unnerf_block  9, 13, $43, $19
	unnerf_block  9, 14, $43, $19
	unnerf_block  9, 15, $43, $19
	unnerf_block  9, 16, $43, $19
	unnerf_block  9, 17, $43, $19
	unnerf_block  9, 18, $43, $19
	unnerf_block  9, 19, $43, $19
	unnerf_block  9, 20, $43, $19
	unnerf_block  9, 21, $43, $19
	unnerf_block  9, 22, $43, $19
	unnerf_block  9, 23, $43, $19
	unnerf_block  9, 24, $43, $19
	unnerf_block  9, 25, $43, $0f
	unnerf_block  8, 15, $4d, $0a
	unnerf_strip 15, 11, $1f, $6b
	unnerf_map_blocks ROUTE_18, 1
	unnerf_block 21,  7, $4d, $53
	unnerf_map_blocks ROUTE_23, 8
	unnerf_block  2,  4, $42, $2a
	unnerf_block  4,  7, $42, $2a
	unnerf_block  2,  8, $42, $2a
	unnerf_block  0, 68, $18, $41
	unnerf_block  0, 69, $2c, $41
	unnerf_block  0, 71, $01, $2c
	unnerf_block  8, 68, $1a, $41
	unnerf_block  8, 69, $28, $41
	unnerf_map_blocks SAFFRON_CITY, 4
	unnerf_block  1,  0, $52, $0a
	unnerf_block  5,  0, $4f, $0f
	unnerf_block 19,  0, $39, $08
	unnerf_block 19,  1, $00, $4d
	unnerf_map_blocks VIRIDIAN_CITY, 9
	unnerf_block  2, 15, $77, $31
	unnerf_block  5, 17, $0a, $0f
	unnerf_block  6, 17, $4d, $0f
	unnerf_block 15, 15, $77, $31
	unnerf_block 14, 17, $4e, $0f
	unnerf_strip 10, 21, $52, $0a
	unnerf_strip 11, 21, $52, $0a
	unnerf_strip 15, 21, $52, $0a
	unnerf_strip 16, 21, $52, $0a
	unnerf_map_blocks PEWTER_CITY, 17
	unnerf_block 15, 17, $0a, $77
	unnerf_block 16, 17, $0a, $77
	unnerf_block 17, 17, $0a, $77
	unnerf_block 18, 17, $0a, $77
	unnerf_block 17, 14, $4d, $53
	unnerf_block 19, 13, $0a, $4d
	unnerf_block 19, 14, $0a, $4d
	unnerf_block 19, 15, $0a, $4d
	unnerf_block 19, 16, $0a, $4d
	unnerf_block 19, 17, $0a, $4f
	unnerf_block  2, 16, $51, $0a
	unnerf_block  0, 17, $0a, $0f
	unnerf_block  1, 17, $0a, $52
	unnerf_block  2, 17, $0a, $52
	unnerf_block  3, 17, $0a, $52
	unnerf_block  4, 17, $0a, $52
	unnerf_block  5, 17, $0a, $52
	unnerf_map_blocks VERMILION_CITY, 9
	unnerf_block 15,  0, $31, $51
	unnerf_block 16,  0, $31, $51
	unnerf_block 17,  0, $31, $51
	unnerf_block 18,  0, $31, $51
	unnerf_block 19,  0, $31, $3a
	unnerf_block 19,  1, $31, $4d
	unnerf_block 19,  2, $31, $4d
	unnerf_block 19,  3, $31, $4d
	unnerf_block 15,  1, $77, $08
	unnerf_map_blocks CERULEAN_CITY, 12
	unnerf_block  0, 13, $74, $4e
	unnerf_block  0, 14, $74, $4e
	unnerf_block  0, 15, $74, $4e
	unnerf_block  0, 16, $74, $4e
	unnerf_block  2, 16, $50, $52
	unnerf_block  0, 17, $74, $50
	unnerf_block  1, 17, $74, $77
	unnerf_block  2, 17, $74, $77
	unnerf_block  3, 17, $74, $77
	unnerf_block  4, 17, $74, $77
	unnerf_strip 16,  2, $43, $6b
	unnerf_strip 17,  2, $43, $6b
	unnerf_map_blocks LAVENDER_TOWN, 1
	unnerf_strip 12, 14, $43, $19
	unnerf_map_blocks ROUTE_11, 3
	unnerf_strip  2,  0, $31, $4d
	unnerf_strip  2,  1, $31, $4d
	unnerf_strip  2,  2, $31, $4d
	unnerf_map_blocks ROUTE_22, 4
	unnerf_strip  3,  0, $2c, $41
	unnerf_strip 11,  0, $28, $41
	unnerf_strip  3,  2, $01, $2c
	unnerf_strip 25, 14, $77, $31
	unnerf_map_blocks ROUTE_3, 4
	unnerf_strip  2, 12, $0a, $4d
	unnerf_strip  0, 13, $4d, $53
	unnerf_strip  2, 13, $0a, $4d
	unnerf_strip  2, 14, $0a, $4d
	unnerf_map_blocks ROUTE_4, 3
	unnerf_strip 48, 12, $74, $4e
	unnerf_strip 48, 13, $74, $4e
	unnerf_strip 48, 14, $74, $4e
	unnerf_map_blocks ROUTE_5, 5
	unnerf_strip  0,  1, $50, $52
	unnerf_strip  0,  2, $74, $77
	unnerf_strip  1,  2, $74, $77
	unnerf_strip  2,  2, $74, $77
	unnerf_strip  3, 21, $4f, $0f
	unnerf_map_blocks ROUTE_8, 1
	unnerf_strip  2,  0, $00, $4d
	unnerf_blocks_end

UnNerfExtraWarps:
	unnerf_extra_warps SS_ANNE_B1F, 1, 7
	unnerf_warp 27,  3, SS_ANNE_B1F_ROOMS, 11
	unnerf_extra_warps SS_ANNE_B1F_ROOMS, 2, 12
	unnerf_warp 22, 15, SS_ANNE_B1F, 7
	unnerf_warp 23, 15, SS_ANNE_B1F, 7
	db -1

UnNerfAreas:
	unnerf_area ROUTE_1,       2,  3, 14, 17, UNNERF_KIND_GRASS
	unnerf_area ROUTE_2,       0,  7, 20, 21, UNNERF_KIND_GRASS
	unnerf_area ROUTE_25,     56, 59,  2, 13, UNNERF_KIND_WATER
	unnerf_area ROUTE_25,     36, 59, 14, 17, UNNERF_KIND_WATER
	unnerf_area ROUTE_24,     16, 19, 22, 34, UNNERF_KIND_WATER
	unnerf_area ROUTE_6,       0,  6, 32, 35, UNNERF_KIND_WATER
	unnerf_area ROUTE_12,     16, 18,  4,  7, UNNERF_KIND_WATER
	unnerf_area FUCHSIA_CITY,  5, 11, 16, 18, UNNERF_KIND_WATER
	unnerf_area ROUTE_13,      4, 34, 14, 16, UNNERF_KIND_WATER
	unnerf_area ROUTE_14,     16, 18, 20, 49, UNNERF_KIND_WATER
	unnerf_glitch_area ROUTE_14, 20, 255,  0, 255
	unnerf_glitch_area ROUTE_14,  0, 255, 54, 255
	db -1

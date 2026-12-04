DEF UNNERF_TILE_X EQU 8
DEF UNNERF_SIDE_GRASS_COUNT EQU 81
DEF UNNERF_AREA_ANY EQU 0
DEF UNNERF_AREA_GRASS EQU 1
DEF UNNERF_AREA_WATER EQU 2
DEF UNNERF_AREA_KIND_MASK EQU 3
DEF UNNERF_AREA_KIND EQU 5
DEF UNNERF_AREA_RATE EQU 6
DEF UNNERF_AREA_ROW EQU 7
DEF UNNERF_AREA_GLITCH_BIT EQU 7
DEF UNNERF_AREA_GLITCH EQU 1 << UNNERF_AREA_GLITCH_BIT

MACRO unnerf_block_map
	db \1, \2
ENDM

MACRO unnerf_block
	ASSERT \2 < \1_WIDTH && \3 < \1_HEIGHT
	dw wOverworldMap + (\3 + 3) * (\1_WIDTH + 6) + \2 + 3
	db \4
ENDM

MACRO unnerf_strip
	ASSERT \2 < \1_WIDTH + 6 && \3 < \1_HEIGHT + 6
	dw wOverworldMap + \3 * (\1_WIDTH + 6) + \2
	db \4
ENDM

MACRO unnerf_area
	db \1, \2, \3, \4, \5, \6, \7
ENDM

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
	cp -1
	ret z
	ld b, [hl]
	inc hl
	cp c
	jr z, .apply
.skip
	inc hl
	inc hl
	inc hl
	dec b
	jr nz, .skip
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

UnNerfAreaLookupPos:
	lb de, 0, 1
	jr UnNerfAreaLookup

UnNerfAreaLookupTile:
	lda_coord UNNERF_TILE_X, 9
	ld d, a
	ld e, 0
UnNerfAreaLookup:
	ld a, [wNumHoFTeams]
	and a
	ret z
	ld hl, UnNerfEncounterAreas
.loop
	ld a, [hl]
	cp -1
	jr z, .none
	push hl
	ld b, a
	ld a, [wCurMap]
	cp b
	jr nz, .next
	inc hl
	ld a, [wXCoord]
	ld c, a
	cp [hl]
	jr c, .next
	inc hl
	ld a, [hl]
	cp c
	jr c, .next
	inc hl
	ld a, [wYCoord]
	ld c, a
	cp [hl]
	jr c, .next
	inc hl
	ld a, [hl]
	cp c
	jr c, .next
	bit 0, e
	jr nz, .found
	inc hl
	ld a, [hl]
	and UNNERF_AREA_KIND_MASK
	jr z, .found
	cp UNNERF_AREA_GRASS
	ld a, [wGrassTile]
	jr z, .gotTile
	ld a, $14
.gotTile
	cp d
	jr z, .found
.next
	pop hl
	ld bc, UNNERF_AREA_ROW
	add hl, bc
	jr .loop
.found
	pop hl
	scf
	ret
.none
	and a
	ret

UnNerfEncounterRate::
	call UnNerfAreaLookupTile
	jr nc, .native
	ld bc, UNNERF_AREA_RATE
	add hl, bc
	ld l, [hl]
	scf
	ret
.native
	hlcoord UNNERF_TILE_X, 9
	ld c, [hl]
	ld a, [wGrassTile]
	cp c
	ld a, [wGrassRate]
	jr z, .rate
	ld a, $14
	cp c
	ld a, [wWaterRate]
	jr z, .rate
	and a
	ret
.rate
	ld l, a
	scf
	ret

UnNerfTableBattle:
	ld a, [wIsInBattle]
	dec a
	ret nz
	ld a, [wCurEnemyLevel]
	cp MAX_LEVEL
	ret nz
	push de
	call UnNerfAreaLookupPos
	pop de
	jr nc, .no
	xor a
	ret
.no
	or 1
	ret

UnNerfWildHook::
	call UnNerfAreaLookupTile
	jr nc, .repel
	ld bc, UNNERF_AREA_KIND
	add hl, bc
	bit UNNERF_AREA_GLITCH_BIT, [hl]
	jr nz, .glitch
	ldh a, [hRandomSub]
.pick
	cp 256 / UNNERF_SIDE_GRASS_COUNT * UNNERF_SIDE_GRASS_COUNT
	jr c, .mod
	call Random
	ldh a, [hRandomSub]
	jr .pick
.mod
	cp UNNERF_SIDE_GRASS_COUNT
	jr c, .gotIndex
	sub UNNERF_SIDE_GRASS_COUNT
	jr .mod
.gotIndex
	ld l, a
	ld h, 0
	ld b, h
	ld c, l
	add hl, hl
	add hl, hl
	add hl, bc
	ld bc, UnNerfSideGrassSets
	add hl, bc
	ld a, [hl]
	ld [wCurPartySpecies], a
	ld [wEnemyMonSpecies2], a
	ld a, MAX_LEVEL
	ld [wCurEnemyLevel], a
.repel
	ld a, [wRepelRemainingSteps]
	and a
	ret z
	ld a, [wPartyMon1Level]
	ld b, a
	ld a, [wCurEnemyLevel]
	cp b
	ret
.glitch
	call UnNerfGlitchPick
	ret c
	jr .repel

UnNerfGlitchPick:
	ld c, 0
	ld hl, UnNerfGlitchMons
.count
	ld a, [hli]
	inc hl
	cp -1
	jr z, .counted
	call UnNerfGlitchOwned
	jr z, .count
	inc c
	jr .count
.counted
	ld a, c
	and a
	jr z, .none
	ld b, c
	ld e, 0
.limit
	ld a, e
	add b
	jr c, .gotLimit
	ld e, a
	jr .limit
.gotLimit
	ldh a, [hRandomSub]
.roll
	cp e
	jr c, .mod
	call Random
	ldh a, [hRandomSub]
	jr .roll
.mod
	cp b
	jr c, .gotIndex
	sub b
	jr .mod
.gotIndex
	ld c, a
	ld hl, UnNerfGlitchMons
.find
	ld a, [hli]
	inc hl
	ld d, a
	call UnNerfGlitchOwned
	jr z, .find
	ld a, c
	and a
	jr z, .found
	dec c
	jr .find
.found
	ld a, d
	ld [wCurPartySpecies], a
	ld [wEnemyMonSpecies2], a
	ld a, MAX_LEVEL
	ld [wCurEnemyLevel], a
	and a
	ret
.none
	scf
	ret

UnNerfGlitchOwned:
	push hl
	push de
	push bc
	ld [wPokedexNum], a
	predef IndexToPokedex
	ld a, [wPokedexNum]
	and a
	jr z, .missingNo
	dec a
	ld c, a
	ld b, FLAG_TEST
	ld hl, wPokedexOwned
	predef FlagActionPredef
	ld a, c
	and a
	jr .done
.missingNo
	inc a
.done
	pop bc
	pop de
	pop hl
	ret

UnNerfGlitchWild::
	ld a, [wCurOpponent]
	and a
	jr nz, UnNerfGlitchSpot.no
	ld a, [wCurEnemyLevel]
	cp MAX_LEVEL
	jr nz, UnNerfGlitchSpot.no
UnNerfGlitchSpot::
	call UnNerfAreaLookupPos
	ret nc
	ld bc, UNNERF_AREA_KIND
	add hl, bc
	bit UNNERF_AREA_GLITCH_BIT, [hl]
	jr z, .no
	scf
	ret
.no
	and a
	ret

UnNerfGlitchMoves:
	ld a, [wEnemyMonSpecies]
	ld b, a
	ld hl, UnNerfGlitchMons
.find
	ld a, [hli]
	cp -1
	ret z
	cp b
	ld a, [hli]
	jr nz, .find
	ld b, a
	ld hl, wMonHMoves
	ld de, wEnemyMonMoves
	push bc
	ld bc, NUM_MOVES
	call CopyData
	pop bc
	ld a, [wCurPartySpecies]
	push af
	ld a, b
	ld [wCurPartySpecies], a
	ld de, wEnemyMonMoves
	predef WriteMonMoves
	pop af
	ld [wCurPartySpecies], a
	ret

UnNerfSideBattle::
	call UnNerfTableBattle
	jr nz, .no
	ld bc, UNNERF_AREA_KIND
	add hl, bc
	bit UNNERF_AREA_GLITCH_BIT, [hl]
	jr z, .sets
	call UnNerfGlitchMoves
	jr .setDVs
.sets
	ld a, [wEnemyMonSpecies]
	ld b, a
	ld hl, UnNerfSideGrassSets
.find
	ld a, [hli]
	cp -1
	jr z, .no
	cp b
	jr z, .found
	inc hl
	inc hl
	inc hl
	inc hl
	jr .find
.found
	ld de, wEnemyMonMoves
	ld bc, NUM_MOVES
	call CopyData
.setDVs
	ld hl, wEnemyBattleStatus3
	bit TRANSFORMED, [hl]
	jr nz, .gotDVs
	ld hl, wEnemyMonDVs
	bit 0, [hl]
	ld a, $ff
	ld b, a
	jr nz, .storeDVs
	ld a, $fa
	ld b, $aa
.storeDVs
	ld [hli], a
	ld [hl], b
.gotDVs
	ld a, [wEnemyMonDVs]
	cp $ff
	ld hl, UnNerfMaxStatExpMaxDVs - 1
	jr z, .gotTable
	ld hl, UnNerfMaxStatExpShinyDVs - 1
.gotTable
	ld de, wEnemyMonMaxHP
	ld b, TRUE
	call CalcStats
	ld hl, wEnemyBattleStatus3
	bit TRANSFORMED, [hl]
	jr nz, .done
	ld hl, wEnemyMonMaxHP
	ld a, [hli]
	ld [wEnemyMonHP], a
	ld a, [hl]
	ld [wEnemyMonHP + 1], a
.done
	scf
	ret
.no
	and a
	ret

UnNerfPartyStatExp::
	call UnNerfTableBattle
	ld a, 0
	jr nz, .fill
	push de
	ld hl, MON_MOVES - (MON_HP_EXP - 1)
	add hl, de
	ld d, h
	ld e, l
	ld hl, wEnemyMonMoves
	ld bc, NUM_MOVES
	call CopyData
	pop de
	ld a, $ff
.fill
	ld b, NUM_STATS * 2
.loop
	inc de
	ld [de], a
	dec b
	jr nz, .loop
	ret

UnNerfBoxStatExp::
	call UnNerfTableBattle
	ld a, 0
	jr nz, .fill
	ld a, $ff
.fill
	ld b, NUM_STATS * 2
.loop
	ld [de], a
	inc de
	dec b
	jr nz, .loop
	ret

UnNerfMaxStatExpMaxDVs:
	ds NUM_STATS * 2, $ff
	db $ff, $ff

UnNerfMaxStatExpShinyDVs:
	ds NUM_STATS * 2, $ff
	db $fa, $aa

UnNerfSideGrassSets:
	db RHYDON, EARTHQUAKE, ROCK_SLIDE, BODY_SLAM, SUBSTITUTE
	db NIDOKING, EARTHQUAKE, BLIZZARD, THUNDERBOLT, BODY_SLAM
	db SLOWBRO, AMNESIA, SURF, THUNDER_WAVE, REST
	db EXEGGUTOR, SLEEP_POWDER, PSYCHIC_M, STUN_SPORE, EXPLOSION
	db GENGAR, HYPNOSIS, THUNDERBOLT, NIGHT_SHADE, EXPLOSION
	db NIDOQUEEN, EARTHQUAKE, BLIZZARD, THUNDERBOLT, BODY_SLAM
	db ARCANINE, FIRE_BLAST, BODY_SLAM, HYPER_BEAM, AGILITY
	db GYARADOS, BLIZZARD, THUNDERBOLT, BODY_SLAM, HYPER_BEAM
	db BLASTOISE, SURF, BLIZZARD, BODY_SLAM, REST
	db FEAROW, DRILL_PECK, DOUBLE_EDGE, HYPER_BEAM, AGILITY
	db ARBOK, GLARE, EARTHQUAKE, BODY_SLAM, HYPER_BEAM
	db PARASECT, SPORE, SLASH, SWORDS_DANCE, HYPER_BEAM
	db GOLEM, EARTHQUAKE, ROCK_SLIDE, BODY_SLAM, EXPLOSION
	db MAGNETON, THUNDERBOLT, THUNDER_WAVE, HYPER_BEAM, REST
	db DRAGONITE, AGILITY, WRAP, BLIZZARD, HYPER_BEAM
	db NINETALES, FIRE_BLAST, BODY_SLAM, CONFUSE_RAY, HYPER_BEAM
	db RAICHU, THUNDERBOLT, THUNDER_WAVE, BODY_SLAM, SEISMIC_TOSS
	db KABUTOPS, SWORDS_DANCE, SLASH, SURF, HYPER_BEAM
	db SEADRA, SURF, BLIZZARD, AGILITY, HYPER_BEAM
	db SANDSLASH, SWORDS_DANCE, EARTHQUAKE, ROCK_SLIDE, BODY_SLAM
	db OMASTAR, SURF, BLIZZARD, SEISMIC_TOSS, REST
	db WIGGLYTUFF, SING, BODY_SLAM, BLIZZARD, THUNDER_WAVE
	db FLAREON, FIRE_BLAST, BODY_SLAM, QUICK_ATTACK, HYPER_BEAM
	db JOLTEON, THUNDERBOLT, THUNDER_WAVE, DOUBLE_KICK, PIN_MISSILE
	db VAPOREON, SURF, BLIZZARD, ACID_ARMOR, REST
	db POLIWRATH, AMNESIA, HYPNOSIS, SURF, PSYCHIC_M
	db BEEDRILL, SWORDS_DANCE, TWINEEDLE, AGILITY, HYPER_BEAM
	db DODRIO, DRILL_PECK, BODY_SLAM, AGILITY, HYPER_BEAM
	db PRIMEAPE, SUBMISSION, ROCK_SLIDE, BODY_SLAM, HYPER_BEAM
	db DUGTRIO, EARTHQUAKE, SLASH, ROCK_SLIDE, SUBSTITUTE
	db VENOMOTH, PSYCHIC_M, SLEEP_POWDER, STUN_SPORE, MEGA_DRAIN
	db DEWGONG, SURF, BLIZZARD, BODY_SLAM, REST
	db BUTTERFREE, PSYCHIC_M, SLEEP_POWDER, STUN_SPORE, MEGA_DRAIN
	db MACHAMP, SUBMISSION, EARTHQUAKE, ROCK_SLIDE, BODY_SLAM
	db GOLDUCK, SURF, BLIZZARD, SEISMIC_TOSS, REST
	db HYPNO, PSYCHIC_M, HYPNOSIS, THUNDER_WAVE, REST
	db GOLBAT, CONFUSE_RAY, DOUBLE_EDGE, MEGA_DRAIN, HYPER_BEAM
	db MUK, SLUDGE, BODY_SLAM, THUNDERBOLT, EXPLOSION
	db KINGLER, CRABHAMMER, SWORDS_DANCE, BODY_SLAM, HYPER_BEAM
	db CLOYSTER, CLAMP, BLIZZARD, EXPLOSION, HYPER_BEAM
	db ELECTRODE, THUNDERBOLT, THUNDER_WAVE, SCREECH, EXPLOSION
	db CLEFABLE, BLIZZARD, THUNDERBOLT, BODY_SLAM, THUNDER_WAVE
	db WEEZING, SLUDGE, THUNDERBOLT, FIRE_BLAST, EXPLOSION
	db PERSIAN, SLASH, BUBBLEBEAM, THUNDERBOLT, HYPER_BEAM
	db MAROWAK, EARTHQUAKE, BLIZZARD, BODY_SLAM, SEISMIC_TOSS
	db ALAKAZAM, PSYCHIC_M, SEISMIC_TOSS, THUNDER_WAVE, RECOVER
	db PIDGEOT, DOUBLE_EDGE, HYPER_BEAM, AGILITY, SKY_ATTACK
	db STARMIE, PSYCHIC_M, BLIZZARD, THUNDER_WAVE, RECOVER
	db VENUSAUR, RAZOR_LEAF, SLEEP_POWDER, BODY_SLAM, SWORDS_DANCE
	db TENTACRUEL, WRAP, SWORDS_DANCE, BLIZZARD, HYPER_BEAM
	db SEAKING, SURF, BLIZZARD, AGILITY, DOUBLE_EDGE
	db RAPIDASH, FIRE_BLAST, BODY_SLAM, AGILITY, HYPER_BEAM
	db RATICATE, SUPER_FANG, BODY_SLAM, BLIZZARD, HYPER_BEAM
	db CHARIZARD, FIRE_BLAST, EARTHQUAKE, SWORDS_DANCE, HYPER_BEAM
	db VILEPLUME, SLEEP_POWDER, STUN_SPORE, MEGA_DRAIN, SWORDS_DANCE
	db VICTREEBEL, RAZOR_LEAF, WRAP, SLEEP_POWDER, HYPER_BEAM
	db KANGASKHAN, BODY_SLAM, HYPER_BEAM, EARTHQUAKE, ROCK_SLIDE
	db LICKITUNG, SWORDS_DANCE, BODY_SLAM, HYPER_BEAM, EARTHQUAKE
	db LAPRAS, BLIZZARD, THUNDERBOLT, BODY_SLAM, CONFUSE_RAY
	db SCYTHER, SWORDS_DANCE, SLASH, AGILITY, HYPER_BEAM
	db PINSIR, SWORDS_DANCE, BODY_SLAM, HYPER_BEAM, SEISMIC_TOSS
	db TANGELA, SLEEP_POWDER, SWORDS_DANCE, BODY_SLAM, HYPER_BEAM
	db ONIX, EARTHQUAKE, ROCK_SLIDE, EXPLOSION, BODY_SLAM
	db CHANSEY, ICE_BEAM, THUNDERBOLT, THUNDER_WAVE, SOFTBOILED
	db MR_MIME, PSYCHIC_M, THUNDERBOLT, THUNDER_WAVE, SEISMIC_TOSS
	db HITMONLEE, HI_JUMP_KICK, BODY_SLAM, SEISMIC_TOSS, MEDITATE
	db HITMONCHAN, SUBMISSION, BODY_SLAM, SEISMIC_TOSS, AGILITY
	db MAGMAR, FIRE_BLAST, PSYCHIC_M, CONFUSE_RAY, HYPER_BEAM
	db ELECTABUZZ, THUNDERBOLT, PSYCHIC_M, THUNDER_WAVE, SEISMIC_TOSS
	db TAUROS, BODY_SLAM, HYPER_BEAM, BLIZZARD, EARTHQUAKE
	db FARFETCHD, SWORDS_DANCE, SLASH, AGILITY, BODY_SLAM
	db JYNX, LOVELY_KISS, BLIZZARD, PSYCHIC_M, REST
	db DITTO, TRANSFORM, NO_MOVE, NO_MOVE, NO_MOVE
	db SNORLAX, BODY_SLAM, HYPER_BEAM, EARTHQUAKE, SELFDESTRUCT
	db PORYGON, PSYCHIC_M, ICE_BEAM, THUNDER_WAVE, RECOVER
	db AERODACTYL, DOUBLE_EDGE, FIRE_BLAST, AGILITY, HYPER_BEAM
	db MEW, PSYCHIC_M, BLIZZARD, THUNDER_WAVE, SOFTBOILED
	db MOLTRES, FIRE_BLAST, FIRE_SPIN, AGILITY, HYPER_BEAM
	db ARTICUNO, BLIZZARD, AGILITY, REST, HYPER_BEAM
	db ZAPDOS, THUNDERBOLT, DRILL_PECK, THUNDER_WAVE, AGILITY
	db MEWTWO, PSYCHIC_M, AMNESIA, RECOVER, BLIZZARD
.end
	db -1

	ASSERT (UnNerfSideGrassSets.end - UnNerfSideGrassSets) == UNNERF_SIDE_GRASS_COUNT * 5

INCLUDE "data/maps/unnerf_areas.asm"
INCLUDE "data/maps/unnerf_glitch.asm"

MACRO unnerf_special_move
	bit 0, c
	ret z
	ld a, [wCurPartySpecies]
	ld b, a
	ld a, c
	swap a
	and 3
	ld c, a
	push de
	ld hl, .Table
	ld d, 0
.count
	ld a, [hli]
	cp -1
	jr z, .counted
	cp b
	jr nz, .skip
	inc d
.skip
	inc hl
	jr .count
.counted
	ld a, d
	and a
	jr z, .none
	ld a, c
.mod
	cp d
	jr c, .picked
	sub d
	jr .mod
.picked
	ld c, a
	ld hl, .Table
.find
	ld a, [hli]
	cp b
	jr nz, .next
	ld a, c
	and a
	jr z, .found
	dec c
.next
	inc hl
	jr .find
.found
	ld c, [hl]
	pop hl
	ld b, NUM_MOVES
.slot
	ld a, [hl]
	cp c
	ret z
	and a
	jr z, .write
	dec b
	jr z, .write
	inc hl
	jr .slot
.write
	ld [hl], c
	ret
.none
	pop de
	ret

.Table:
	db SPEAROW, SONICBOOM
	db NIDORAN_F, LOVELY_KISS
	db NIDORAN_M, LOVELY_KISS
	db ODDISH, LEECH_SEED
	db PSYDUCK, PETAL_DANCE
	db PSYDUCK, TRI_ATTACK
	db POLIWAG, GROWTH
	db POLIWAG, LOVELY_KISS
	db MACHOP, THRASH
	db BELLSPROUT, LOVELY_KISS
	db TENTACOOL, CONFUSE_RAY
	db PONYTA, LOW_KICK
	db DODUO, LOW_KICK
	db MAGNEMITE, AGILITY
	db VOLTORB, AGILITY
	db ONIX, SHARPEN
	db DROWZEE, AMNESIA
	db CUBONE, FURY_ATTACK
	db LICKITUNG, DOUBLESLAP
	db HORSEA, HAZE
	db GOLDEEN, SWORDS_DANCE
	db SCYTHER, SONICBOOM
	db PINSIR, ROCK_THROW
	db TAUROS, QUICK_ATTACK
	db MAGIKARP, BUBBLE
	db LAPRAS, BITE
	db EEVEE, GROWTH
	db OMANYTE, ROCK_THROW
	db KABUTO, ROCK_THROW
	db AERODACTYL, ROCK_THROW
	db SNORLAX, LOVELY_KISS
	db SNORLAX, SPLASH
	db DRATINI, HYDRO_PUMP
	db -1
ENDM

MACRO unnerf_map_blocks
	IF DEF(UNNERF_ROWS_LEFT)
		ASSERT UNNERF_ROWS_LEFT == 0, "block count"
	ENDC
	db \1, \2
	DEF UNNERF_ROWS_LEFT = \2
	DEF UNNERF_MAP_WIDTH = \1_WIDTH
	DEF UNNERF_MAP_HEIGHT = \1_HEIGHT
ENDM

MACRO unnerf_block
	ASSERT (\1) < UNNERF_MAP_WIDTH && (\2) < UNNERF_MAP_HEIGHT
	ASSERT (\3) != (\4)
	dw wOverworldMap + ((\2) + MAP_BORDER) * (UNNERF_MAP_WIDTH + MAP_BORDER * 2) + (\1) + MAP_BORDER
	db \4
	DEF UNNERF_ROWS_LEFT -= 1
ENDM

MACRO unnerf_strip
	ASSERT (\1) < UNNERF_MAP_WIDTH + MAP_BORDER * 2 && (\2) < UNNERF_MAP_HEIGHT + MAP_BORDER * 2
	ASSERT (\1) < MAP_BORDER || (\1) >= UNNERF_MAP_WIDTH + MAP_BORDER || (\2) < MAP_BORDER || (\2) >= UNNERF_MAP_HEIGHT + MAP_BORDER
	ASSERT (\3) != (\4)
	dw wOverworldMap + (\2) * (UNNERF_MAP_WIDTH + MAP_BORDER * 2) + (\1)
	db \4
	DEF UNNERF_ROWS_LEFT -= 1
ENDM

MACRO unnerf_blocks_end
	ASSERT UNNERF_ROWS_LEFT == 0, "block count"
	db -1
ENDM

MACRO unnerf_extra_warps
	db \1, \2, \3
ENDM

MACRO unnerf_warp
	db \2, \1, \4 - 1, \3
ENDM

MACRO unnerf_area
	ASSERT ((\6) & ~UNNERF_KIND_MASK) == 0
	db \1, \2, \3, \4, \5, \6, UNNERF_AREA_RATE_DEFAULT
ENDM

MACRO unnerf_glitch_area
	ASSERT (\1) == ROUTE_14
	ASSERT (\2) >= ROUTE_14_WIDTH * 2 || (\4) >= ROUTE_14_HEIGHT * 2
	ASSERT (\2) <= (\3) && (\4) <= (\5)
	db \1, \2, \3, \4, \5, UNNERF_KIND_ANY | UNNERF_LIST_GLITCH, UNNERF_GLITCH_RATE
ENDM

MACRO unnerf_glitch_mon
	ASSERT (\1) > NUM_POKEMON_INDEXES && (\1) < $ff
	ASSERT (\2) >= 1 && (\2) <= NUM_POKEMON_INDEXES
	db \1, \2
ENDM

MACRO unnerf_stat_spread
	DEF _ATK = ((\1) >> 12) & $f
	DEF _DEF = ((\1) >> 8) & $f
	DEF _SPD = ((\1) >> 4) & $f
	DEF _SPC = (\1) & $f
	DEF _HP = ((_ATK & 1) << 3) | ((_DEF & 1) << 2) | ((_SPD & 1) << 1) | (_SPC & 1)
	db _HP, UNNERF_STAT_EXP_BONUS + UNNERF_BAY_LEVEL + 10
	db _ATK, UNNERF_STAT_EXP_BONUS + 5
	db _DEF, UNNERF_STAT_EXP_BONUS + 5
	db _SPD, UNNERF_STAT_EXP_BONUS + 5
	db _SPC, UNNERF_STAT_EXP_BONUS + 5
	PURGE _ATK, _DEF, _SPD, _SPC, _HP
ENDM

MACRO unnerf_regen_ball
	ASSERT (\2) < NUM_TOGGLEABLE_OBJECTS
	ASSERT (\3) == RARE_CANDY || ((\3) >= HP_UP && (\3) <= CALCIUM) || (\3) >= TM_MEGA_PUNCH
	unnerf_regen_toggle \1, \2
ENDM

MACRO unnerf_regen_toggle
	ASSERT (\2) < $100
	db \1, (\2) / 8, ~(1 << ((\2) % 8)) & $ff
ENDM

MACRO unnerf_regen_event
	DEF _MAP = \1
	DEF _BYTE = (\2) / 8
	DEF _MASK = $ff
	SHIFT
	REPT _NARG
		ASSERT (\1) / 8 == _BYTE
		DEF _MASK &= ~(1 << ((\1) % 8))
		SHIFT
	ENDR
	ASSERT _BYTE < $100
	db _MAP, _BYTE, _MASK
	PURGE _MAP, _BYTE, _MASK
ENDM

MACRO unnerf_room_ball_open
	ASSERT (\3) < $100
	db \1, \2, \3, 0, 0
ENDM

MACRO unnerf_room_ball
	ASSERT (\3) < $100
	db \1, \2, \3, (\3) / 8, 1 << ((\3) % 8)
ENDM

MACRO unnerf_regen_hidden
	ASSERT (\2) < MAX_HIDDEN_ITEMS
	db \1, (\2) / 8, ~(1 << ((\2) % 8)) & $ff
ENDM

MACRO unnerf_regen_event_high
	DEF _MAP = \1
	DEF _BYTE = (\2) / 8
	DEF _MASK = $ff
	SHIFT
	REPT _NARG
		ASSERT (\1) / 8 == _BYTE
		DEF _MASK &= ~(1 << ((\1) % 8))
		SHIFT
	ENDR
	ASSERT _BYTE >= $100 && _BYTE < $200
	db _MAP, _BYTE - $100, _MASK
	PURGE _MAP, _BYTE, _MASK
ENDM

MACRO unnerf_glitch_missingno
	ASSERT (\1) == UNNERF_MISSINGNO
	db \1, \1
ENDM

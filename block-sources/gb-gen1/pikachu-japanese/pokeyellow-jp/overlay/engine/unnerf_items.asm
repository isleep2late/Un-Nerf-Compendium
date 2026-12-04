UnNerfMapEntry::
	callfar MarkTownVisitedAndLoadToggleableObjects
	ld a, [wCurMap]
	ld c, a
	ld hl, UnNerfRoomBalls
.room
	ld a, [hli]
	cp -1
	jr z, .gate
	cp c
	jr z, .append
	ld de, UNNERF_ROOM_BALL_ROW - 1
	add hl, de
	jr .room
.append
	ld de, wToggleableObjectList
.listEnd
	ld a, [de]
	cp -1
	jr z, .write
	inc de
	inc de
	jr .listEnd
.write
	ld a, [hli]
	ld [de], a
	inc de
	ld a, [hli]
	ld [de], a
	inc de
	ld a, -1
	ld [de], a
	ld a, [hli]
	ld e, a
	ld d, 0
	ld a, [wNumHoFTeams]
	and a
	jr nz, .shown
	push hl
	ld hl, wToggleableObjectFlags
	add hl, de
	pop de
	ld a, [de]
	or [hl]
	ld [hl], a
	ld h, d
	ld l, e
.shown
	inc hl
	jr .room
.gate
	ld a, [wNumHoFTeams]
	and a
	ret z
	ld a, [wStatusFlags4]
	bit BIT_BATTLE_OVER_OR_BLACKOUT, a
	ret nz
	ld hl, UnNerfRegenToggles
	ld de, wToggleableObjectFlags
	call .apply
	ld hl, UnNerfRegenEvents
	ld de, wEventFlags
	call .apply
	ld hl, UnNerfRegenEventsHigh
	ld de, wEventFlags + $100
	call .apply
	ld hl, UnNerfRegenHidden
	ld de, wObtainedHiddenItemsFlags
	call .apply
	ld a, c
	cp SILPH_CO_7F
	jr nz, .notSilph7F
	ld hl, wStatusFlags4
	res BIT_GOT_LAPRAS, [hl]
.notSilph7F
	ld a, c
	cp ROUTE_22
	ret nz
	ld hl, wToggleableObjectFlags + TOGGLE_ROUTE_22_RIVAL_2 / 8
	set TOGGLE_ROUTE_22_RIVAL_2 % 8, [hl]
	ret
.apply
	ld a, [hli]
	cp -1
	ret z
	cp c
	jr nz, .skip
	push de
	ld a, [hli]
	add e
	ld e, a
	adc d
	sub e
	ld d, a
	ld a, [de]
	and [hl]
	ld [de], a
	pop de
	inc hl
	jr .apply
.skip
	inc hl
	inc hl
	jr .apply

UnNerfRoomBalls:
	unnerf_room_ball LANCES_ROOM, LANCESROOM_LANCE + 1, UNNERF_TOGGLE_LANCE_BALL
	unnerf_room_ball SS_ANNE_B1F_ROOMS, SSANNEB1FROOMS_PP_UP, UNNERF_TOGGLE_CABIN_BALL
	unnerf_room_ball_open OAKS_LAB, UNNERF_LAB_BALL_SPRITE, UNNERF_TOGGLE_CLEFAIRY_BALL
	db -1

UnNerfRegenToggles:
	unnerf_regen_ball ROUTE_4, TOGGLE_ROUTE_4_ITEM, TM_WHIRLWIND
	unnerf_regen_ball ROUTE_9, TOGGLE_ROUTE_9_ITEM, TM_TELEPORT
	unnerf_regen_ball ROUTE_12, TOGGLE_ROUTE_12_ITEM_1, TM_PAY_DAY
	unnerf_regen_ball ROUTE_15, TOGGLE_ROUTE_15_ITEM, TM_RAGE
	unnerf_regen_ball ROUTE_24, TOGGLE_ROUTE_24_ITEM, TM_THUNDER_WAVE
	unnerf_regen_ball ROUTE_25, TOGGLE_ROUTE_25_ITEM, TM_SEISMIC_TOSS
	unnerf_regen_ball POWER_PLANT, TOGGLE_POWER_PLANT_ITEM_4, TM_THUNDER
	unnerf_regen_ball MT_MOON_1F, TOGGLE_MT_MOON_1F_ITEM_6, TM_WATER_GUN
	unnerf_regen_ball SS_ANNE_1F_ROOMS, TOGGLE_SS_ANNE_1F_ROOMS_ITEM, TM_BODY_SLAM
	unnerf_regen_ball SS_ANNE_B1F_ROOMS, TOGGLE_SS_ANNE_B1F_ROOMS_ITEM_2, TM_REST
	unnerf_regen_ball VICTORY_ROAD_3F, TOGGLE_VICTORY_ROAD_3F_ITEM_2, TM_EXPLOSION
	unnerf_regen_ball ROCKET_HIDEOUT_B3F, TOGGLE_ROCKET_HIDEOUT_B3F_ITEM_1, TM_DOUBLE_EDGE
	unnerf_regen_ball SILPH_CO_7F, TOGGLE_SILPH_CO_7F_ITEM_2, TM_SWORDS_DANCE
	unnerf_regen_ball SILPH_CO_10F, TOGGLE_SILPH_CO_10F_ITEM_1, TM_EARTHQUAKE
	unnerf_regen_ball POKEMON_MANSION_B1F, TOGGLE_POKEMON_MANSION_B1F_ITEM_3, TM_BLIZZARD
	unnerf_regen_ball POKEMON_MANSION_B1F, TOGGLE_POKEMON_MANSION_B1F_ITEM_4, TM_SOLARBEAM
	unnerf_regen_ball SAFARI_ZONE_NORTH, TOGGLE_SAFARI_ZONE_NORTH_ITEM_2, TM_SKULL_BASH
	unnerf_regen_ball VICTORY_ROAD_1F, TOGGLE_VICTORY_ROAD_1F_ITEM_1, TM_SKY_ATTACK
	unnerf_regen_ball CERULEAN_CAVE_1F, TOGGLE_CERULEAN_CAVE_1F_ITEM_1, RARE_CANDY
	unnerf_regen_ball POKEMON_TOWER_6F, TOGGLE_POKEMON_TOWER_6F_ITEM_1, RARE_CANDY
	unnerf_regen_ball WARDENS_HOUSE, TOGGLE_WARDENS_HOUSE_ITEM, RARE_CANDY
	unnerf_regen_ball POWER_PLANT, TOGGLE_POWER_PLANT_ITEM_3, RARE_CANDY
	unnerf_regen_ball MT_MOON_1F, TOGGLE_MT_MOON_1F_ITEM_3, RARE_CANDY
	unnerf_regen_ball SS_ANNE_2F_ROOMS, TOGGLE_SS_ANNE_2F_ROOMS_ITEM_2, RARE_CANDY
	unnerf_regen_ball ROCKET_HIDEOUT_B3F, TOGGLE_ROCKET_HIDEOUT_B3F_ITEM_2, RARE_CANDY
	unnerf_regen_ball SILPH_CO_10F, TOGGLE_SILPH_CO_10F_ITEM_2, RARE_CANDY
	unnerf_regen_ball POKEMON_MANSION_B1F, TOGGLE_POKEMON_MANSION_B1F_ITEM_1, RARE_CANDY
	unnerf_regen_ball CERULEAN_CAVE_2F, TOGGLE_CERULEAN_CAVE_2F_ITEM_1, RARE_CANDY
	unnerf_regen_ball VICTORY_ROAD_1F, TOGGLE_VICTORY_ROAD_1F_ITEM_2, RARE_CANDY
	unnerf_regen_ball ROUTE_2, TOGGLE_ROUTE_2_ITEM_2, HP_UP
	unnerf_regen_ball POKEMON_TOWER_4F, TOGGLE_POKEMON_TOWER_4F_ITEM_3, HP_UP
	unnerf_regen_ball POWER_PLANT, TOGGLE_POWER_PLANT_ITEM_2, HP_UP
	unnerf_regen_ball MT_MOON_B2F, TOGGLE_MT_MOON_B2F_ITEM_1, HP_UP
	unnerf_regen_ball ROCKET_HIDEOUT_B4F, TOGGLE_ROCKET_HIDEOUT_B4F_ITEM_1, HP_UP
	unnerf_regen_ball SILPH_CO_6F, TOGGLE_SILPH_CO_6F_ITEM_1, HP_UP
	unnerf_regen_ball SILPH_CO_5F, TOGGLE_SILPH_CO_5F_ITEM_2, PROTEIN
	unnerf_regen_ball SAFARI_ZONE_NORTH, TOGGLE_SAFARI_ZONE_NORTH_ITEM_1, PROTEIN
	unnerf_regen_ball ROUTE_12, TOGGLE_ROUTE_12_ITEM_2, IRON
	unnerf_regen_ball ROCKET_HIDEOUT_B4F, TOGGLE_ROCKET_HIDEOUT_B4F_ITEM_3, IRON
	unnerf_regen_ball POKEMON_MANSION_3F, TOGGLE_POKEMON_MANSION_3F_ITEM_2, IRON
	unnerf_regen_ball POKEMON_MANSION_1F, TOGGLE_POKEMON_MANSION_1F_ITEM_2, CARBOS
	unnerf_regen_ball POWER_PLANT, TOGGLE_POWER_PLANT_ITEM_1, CARBOS
	unnerf_regen_ball SILPH_CO_10F, TOGGLE_SILPH_CO_10F_ITEM_3, CARBOS
	unnerf_regen_ball SAFARI_ZONE_EAST, TOGGLE_SAFARI_ZONE_EAST_ITEM_3, CARBOS
	unnerf_regen_ball SILPH_CO_7F, TOGGLE_SILPH_CO_7F_ITEM_1, CALCIUM
	unnerf_regen_ball POKEMON_MANSION_2F, TOGGLE_POKEMON_MANSION_2F_ITEM, CALCIUM
	unnerf_regen_toggle VIRIDIAN_GYM, TOGGLE_VIRIDIAN_GYM_GIOVANNI
	unnerf_regen_toggle CERULEAN_CITY, TOGGLE_CERULEAN_ROCKET
	unnerf_regen_toggle INDIGO_PLATEAU_LOBBY, UNNERF_TOGGLE_LANCE_BALL
	unnerf_regen_toggle SS_ANNE_B1F_ROOMS, UNNERF_TOGGLE_CABIN_BALL
	unnerf_regen_toggle POWER_PLANT, TOGGLE_ZAPDOS
	unnerf_regen_toggle VICTORY_ROAD_2F, TOGGLE_MOLTRES
	unnerf_regen_toggle CERULEAN_CAVE_B1F, TOGGLE_MEWTWO
	unnerf_regen_toggle SEAFOAM_ISLANDS_B4F, TOGGLE_ARTICUNO
	unnerf_regen_toggle ROUTE_12, TOGGLE_ROUTE_12_SNORLAX
	unnerf_regen_toggle ROUTE_16, TOGGLE_ROUTE_16_SNORLAX
	unnerf_regen_toggle POWER_PLANT, TOGGLE_VOLTORB_1
	unnerf_regen_toggle POWER_PLANT, TOGGLE_VOLTORB_2
	unnerf_regen_toggle POWER_PLANT, TOGGLE_VOLTORB_3
	unnerf_regen_toggle POWER_PLANT, TOGGLE_ELECTRODE_1
	unnerf_regen_toggle POWER_PLANT, TOGGLE_VOLTORB_4
	unnerf_regen_toggle POWER_PLANT, TOGGLE_VOLTORB_5
	unnerf_regen_toggle POWER_PLANT, TOGGLE_ELECTRODE_2
	unnerf_regen_toggle POWER_PLANT, TOGGLE_VOLTORB_6
	unnerf_regen_toggle CELADON_MANSION_ROOF_HOUSE, TOGGLE_CELADON_MANSION_EEVEE_GIFT
	unnerf_regen_toggle FIGHTING_DOJO, TOGGLE_FIGHTING_DOJO_GIFT_1
	unnerf_regen_toggle FIGHTING_DOJO, TOGGLE_FIGHTING_DOJO_GIFT_2
	unnerf_regen_toggle MT_MOON_B2F, TOGGLE_MT_MOON_B2F_FOSSIL_1
	unnerf_regen_toggle MT_MOON_B2F, TOGGLE_MT_MOON_B2F_FOSSIL_2
	unnerf_regen_toggle MUSEUM_1F, TOGGLE_OLD_AMBER
	unnerf_regen_toggle CERULEAN_MELANIES_HOUSE, TOGGLE_CERULEAN_BULBASAUR
	db -1

UnNerfRegenEvents:
	unnerf_regen_event PEWTER_GYM, EVENT_GOT_TM34
	unnerf_regen_event CERULEAN_GYM, EVENT_GOT_TM11
	unnerf_regen_event VERMILION_GYM, EVENT_GOT_TM24
	unnerf_regen_event CELADON_GYM, EVENT_GOT_TM21
	unnerf_regen_event FUCHSIA_GYM, EVENT_GOT_TM06
	unnerf_regen_event SAFFRON_GYM, EVENT_GOT_TM46
	unnerf_regen_event CINNABAR_GYM, EVENT_GOT_TM38
	unnerf_regen_event VIRIDIAN_GYM, EVENT_GOT_TM27
	unnerf_regen_event VIRIDIAN_CITY, EVENT_GOT_TM42
	unnerf_regen_event CELADON_CITY, EVENT_GOT_TM41
	unnerf_regen_event CELADON_MART_3F, EVENT_GOT_TM18
	unnerf_regen_event CELADON_MART_ROOF, EVENT_GOT_TM13, EVENT_GOT_TM48, EVENT_GOT_TM49
	unnerf_regen_event COPYCATS_HOUSE_2F, EVENT_GOT_TM31
	unnerf_regen_event MR_PSYCHICS_HOUSE, EVENT_GOT_TM29
	unnerf_regen_event ROUTE_12_GATE_2F, EVENT_GOT_TM39
	unnerf_regen_event CINNABAR_LAB_METRONOME_ROOM, EVENT_GOT_TM35
	unnerf_regen_event SILPH_CO_2F, EVENT_GOT_TM36
	unnerf_regen_event ROUTE_22, EVENT_ROUTE22_RIVAL_WANTS_BATTLE, EVENT_2ND_ROUTE22_RIVAL_BATTLE
	unnerf_regen_event SILPH_CO_11F, EVENT_GOT_MASTER_BALL
	unnerf_regen_event POWER_PLANT, EVENT_BEAT_ZAPDOS
	unnerf_regen_event VICTORY_ROAD_2F, EVENT_BEAT_MOLTRES
	unnerf_regen_event ROUTE_12, EVENT_FIGHT_ROUTE12_SNORLAX, EVENT_BEAT_ROUTE12_SNORLAX
	unnerf_regen_event ROUTE_16, EVENT_FIGHT_ROUTE16_SNORLAX, EVENT_BEAT_ROUTE16_SNORLAX
	unnerf_regen_event POWER_PLANT, EVENT_BEAT_POWER_PLANT_VOLTORB_0
	unnerf_regen_event POWER_PLANT, EVENT_BEAT_POWER_PLANT_VOLTORB_1
	unnerf_regen_event POWER_PLANT, EVENT_BEAT_POWER_PLANT_VOLTORB_2
	unnerf_regen_event POWER_PLANT, EVENT_BEAT_POWER_PLANT_VOLTORB_3
	unnerf_regen_event POWER_PLANT, EVENT_BEAT_POWER_PLANT_VOLTORB_4
	unnerf_regen_event POWER_PLANT, EVENT_BEAT_POWER_PLANT_VOLTORB_5
	unnerf_regen_event POWER_PLANT, EVENT_BEAT_POWER_PLANT_VOLTORB_6
	unnerf_regen_event POWER_PLANT, EVENT_BEAT_POWER_PLANT_VOLTORB_7
	unnerf_regen_event VERMILION_DOCK, EVENT_UNNERF_CAUGHT_TRUCK_MEW
	unnerf_regen_event FIGHTING_DOJO, EVENT_GOT_HITMONLEE, EVENT_GOT_HITMONCHAN
	unnerf_regen_event MT_MOON_B2F, EVENT_GOT_DOME_FOSSIL
	unnerf_regen_event MT_MOON_B2F, EVENT_GOT_HELIX_FOSSIL
	unnerf_regen_event MUSEUM_1F, EVENT_GOT_OLD_AMBER
	unnerf_regen_event MT_MOON_POKECENTER, EVENT_BOUGHT_MAGIKARP
	unnerf_regen_event CERULEAN_MELANIES_HOUSE, EVENT_GOT_BULBASAUR_IN_CERULEAN
	unnerf_regen_event ROUTE_24, EVENT_54F
	unnerf_regen_event VERMILION_CITY, EVENT_GOT_SQUIRTLE_FROM_OFFICER_JENNY
	db -1

UnNerfRegenEventsHigh:
	unnerf_regen_event_high CERULEAN_CAVE_B1F, EVENT_BEAT_MEWTWO
	unnerf_regen_event_high SEAFOAM_ISLANDS_B4F, EVENT_BEAT_ARTICUNO
	db -1

UnNerfRegenHidden:
	unnerf_regen_hidden POKEMON_MANSION_B1F, 3
	unnerf_regen_hidden ROUTE_13, 31
	unnerf_regen_hidden ROUTE_17, 32
	unnerf_regen_hidden CERULEAN_CITY, 48
	db -1

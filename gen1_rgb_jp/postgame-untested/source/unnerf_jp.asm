INCLUDE "charmap_jp.asm"
INCLUDE "addrs.inc"
INCLUDE "side_grass_consts.inc"

DEF NUM_MOVES EQU 4
DEF TRUCK_LEVEL EQU 5
DEF EV_SS_ANNE_LEFT_BIT EQU 2
DEF EV_PENDING_BIT EQU 6
DEF EV_CAUGHT_BIT EQU 7
DEF EV_PARITY_BIT EQU 0
DEF OPP_PROF_OAK EQU $E2
DEF CHARMANDER EQU $B0
DEF NUM_STATS EQU 5
DEF TRANSFORMED EQU 3
DEF ROUTE_1 EQU $0c
DEF PROF_OAK EQU OPP_PROF_OAK - $c8
DEF SIDE_GRASS_MAX_X EQU 3
DEF SIDE_GRASS_LEVEL EQU 100
DEF MAX_STAT_EXP_BONUS EQU 255 / 4 * SIDE_GRASS_LEVEL / 100
DEF NUM_SIDE_GRASS_SETS EQU 81
DEF UNNERF_OAK_TEXT_ID EQU $20
DEF hSpriteIndexOrTextID EQU $ff8c
DEF hRandomSub EQU $ffd4
DEF EV_STARTED_WALKING_BIT EQU 4
DEF EV_WALKED_OUT_BIT EQU 5
DEF KIND_MASK EQU $0f
DEF KIND_GRASS EQU 1
DEF KIND_WATER EQU 2
DEF KIND_ANY EQU 3
DEF WATER_TILE EQU $14
DEF AREA_ROW_SIZE EQU 7
DEF AREA_KIND EQU 5
DEF AREA_RATE EQU 6
DEF LANCES_ROOM EQU $71
DEF HIDDEN_ELIXER_X EQU 22
DEF HIDDEN_ELIXER_Y EQU 1
DEF LIST_GLITCH_BIT EQU 7
DEF GLITCH_ROW_SIZE EQU 4
DEF FLY EQU $13
DEF PARTYMON_STRUCT_LENGTH EQU 44
DEF SPRITE_FACING_UP EQU 4
DEF wSpritePlayerStateData1FacingDirection EQU $c109
DEF hWarpDestinationMap EQU $ff8b
DEF LAST_MAP EQU $ff
DEF ROUTE_14 EQU $19
DEF GLITCH_CITY_WARP EQU 4
DEF BIT_WARP_FROM_CUR_SCRIPT EQU 3
DEF UNNERF_BILLS_TEXT_ID EQU $20

INCLUDE "glitch_consts.inc"
INCLUDE "missingno_consts.inc"

DEF BILLS_PC_Y EQU 4
DEF BILLS_PC_X EQU 1
DEF BILLS_CAPSULE_Y EQU 2
DEF BILLS_CAPSULE_LEFT_X EQU 1
DEF BILLS_CAPSULE_RIGHT_X EQU 6

SECTION "Un-Nerf Home", ROM0[FREE_HOME]

UnNerfBattleMoves:
	ld b, BANK(UnNerfBattleMovesFar)
	ld hl, UnNerfBattleMovesFar
	jp Bankswitch

UnNerfAddMonMoves:
	ld b, BANK(UnNerfAddMonMovesFar)
	ld hl, UnNerfAddMonMovesFar
	jp Bankswitch

UnNerfLoadTileBlockMap:
	call LoadTileBlockMap
	ld b, BANK(UnNerfMapBlocks)
	ld hl, UnNerfMapBlocks
	jp Bankswitch

UnNerfOakLabScript:
	ld b, BANK(UnNerfOakLabScriptFar)
	ld hl, UnNerfOakLabScriptFar
	jp Bankswitch

UnNerfPrintTextDE:
	ld h, d
	ld l, e
	jp PrintText

UnNerfOakLabTextPointers:
	dw UnNerfOakLabText

UnNerfOakLabText:
	db $08
	ld b, CHAMPION_OAK_TEXT_BANK
	ld hl, CHAMPION_OAK_TEXT + 1
	call Bankswitch
	jp TextScriptEnd

UnNerfPromptEnd:
	db $06, $50

UnNerfSSAnneLeft:
	ld a, [wNumHoFTeams]
	and a
	jr z, .native
	xor a
	ret
.native
	ld a, [wUnNerfEventByte]
	bit EV_SS_ANNE_LEFT_BIT, a
	ret

UnNerfLoadDestWarp:
	push hl
	ld e, a
	ld b, BANK(UnNerfCabinLanding)
	ld hl, UnNerfCabinLanding
	call Bankswitch
	pop hl
	ld a, e
	ret c
	jp LoadDestinationWarpPosition

UnNerfLanceTextPointers:
	dw LANCE_TEXT1
	dw PickUpItemText

UnNerfRoofBagFull:
	ld a, [wNumHoFTeams]
	and a
	jr z, .text
	ldh a, [hItemToRemoveID]
	ld b, a
	ld c, 1
	call GiveItem
.text
	ld hl, ROOF_NOROOM_TEXT
	jp PrintText

UnNerfInitBattleSpecies:
	ld b, BANK(UnNerfGlitchWild)
	ld hl, UnNerfGlitchWild
	call Bankswitch
	ld a, [wEnemyMonSpecies2]
	ret nc
	xor a
	ret
UnNerfFlagGuard:
	ld a, c
	inc a
	jr nz, .native
	ld a, [wNumHoFTeams]
	and a
	jr z, .native
	ld c, 1
	ret
.native
	push hl
	push de
	push bc
	jp FLAG_ACTION_ADDR + 3

UnNerfHeaderFix:
	ld a, [wd0b5]
	ld [wMonHIndex], a
	ld b, BANK(UnNerfMissingNoFar)
	ld hl, UnNerfMissingNoFar
	jp Bankswitch
UnNerfHomeEnd:
	ASSERT UnNerfHomeEnd <= FREE_HOME_END

SECTION "Un-Nerf Pikachu", ROMX[PIKACHU_TMHM_ADDR + 6], BANK[PIKACHU_TMHM_BANK]
	db PIKACHU_TMHM6 | $18

SECTION "Un-Nerf Raichu", ROMX[RAICHU_TMHM_ADDR + 6], BANK[RAICHU_TMHM_BANK]
	db RAICHU_TMHM6 | $18

SECTION "Un-Nerf City Script", ROMX[CITY_JR_ADDR], BANK[CITY_BANK]
	ret nz
	nop

SECTION "Un-Nerf Sailor Branch", ROMX[SAILOR_JR_ADDR], BANK[CITY_BANK]
	jr nz, SailorShipDeparted

SECTION "Un-Nerf Sailor", ROMX[SAILOR_TICKET_ADDR], BANK[CITY_BANK]
	ld hl, FlashedText
	jr SailorPrintAndAllow
SailorShipDeparted:
	ld hl, NotHereText
SailorPrintAndAllow:
	call PrintText
	ld a, $4
	ld [wVermilionCityCurScript], a
	nop
	nop
	nop
SailorEnd:
	ASSERT SailorEnd == SAILOR_END_ADDR

SECTION "Un-Nerf Add Site", ROMX[ADD_SITE_ADDR], BANK[ADD_SITE_BANK]
	call UnNerfAddMonMoves
	nop
	nop

SECTION "Un-Nerf Battle Site", ROMX[BAT_SITE_ADDR], BANK[BAT_SITE_BANK]
	call UnNerfBattleMoves
	nop
	nop

SECTION "Un-Nerf Dock Script Call", ROMX[DOCK_SCRIPT_ADDR], BANK[DOCK_BANK]
	call UnNerfDock_Script

SECTION "Un-Nerf Dock Text Pointer", ROMX[DOCK_TEXTPTRS_ADDR], BANK[DOCK_BANK]
	dw VermilionDockTruckText

SECTION "Un-Nerf Dock", ROMX[FREE_DOCK], BANK[DOCK_BANK]

UnNerfDock_Script:
	call EnableAutoTextBoxDrawing
	ld hl, wNumSigns
	ld a, 2
	ld [hli], a
	xor a
	ld [hli], a
	ld [hl], 20
	inc hl
	ld [hli], a
	ld [hl], 21
	ld hl, wSignTextIDs
	inc a
	ld [hli], a
	ld [hl], a
	ld hl, wCurrentMapScriptFlags
	bit 5, [hl]
	res 5, [hl]
	call nz, .removeShip
	ld b, BANK(UnNerfDockCheckCatch)
	ld hl, UnNerfDockCheckCatch
	jp Bankswitch
.removeShip
	ld b, BANK(UnNerfDockShip)
	ld hl, UnNerfDockShip
	jp Bankswitch

VermilionDockTruckText:
	db $08
	ld b, BANK(VermilionDockTruckTextAsm)
	ld hl, VermilionDockTruckTextAsm
	jp Bankswitch

UnNerfOakBank7:
	ld b, BANK(UnNerfOakMain)
	ld hl, UnNerfOakMain
	jp Bankswitch
UnNerfDockEnd:
	ASSERT UnNerfDockEnd <= $8000

SECTION "Un-Nerf Dock Catch Check", ROMX[FREE_CATCH], BANK[FREE_CATCH_BANK]

UnNerfDockCheckCatch:
	ld hl, wUnNerfEventByte
	bit EV_PENDING_BIT, [hl]
	ret z
	ld a, [wBattleResult]
	inc a
	ret z
	res EV_PENDING_BIT, [hl]
	cp $2 + 1
	ret nz
	ld a, [wEnemyMonSpecies2]
	cp MEW
	ret nz
	ld a, [wPartyCount]
	ld b, a
	ld a, [wNumInBox]
	add b
	inc hl
	xor [hl]
	rra
	ret nc
	dec hl
	set EV_CAUGHT_BIT, [hl]
	ret

SECTION "Un-Nerf Dock Ship", ROMX[FREE_SHIP], BANK[FREE_SHIP_BANK]

UnNerfDockRemoveShip:
	ld a, [wUnNerfEventByte]
	bit EV_SS_ANNE_LEFT_BIT, a
	ret z
	ld a, 1
	ld [wNumberOfWarps], a
	ld hl, OW_5_2 - (DOCK_WIDTH + 6)
	ld a, $1
	call .row
	ld hl, OW_5_2
	ld a, $d
	call .row
	ld b, REDRAW_BANK
	ld hl, RedrawMapView
	jp Bankswitch

.row
	ld [hli], a
	ld [hli], a
	ld [hli], a
	ld [hl], a
	ret

SECTION "Un-Nerf Truck", ROMX[FREE_TRUCK], BANK[FREE_TRUCK_BANK]

VermilionDockTruckTextAsm:
	ld hl, wUnNerfEventByte
	bit EV_CAUGHT_BIT, [hl]
	jr z, .notCaught
	ld hl, .JustATruckText
	call PrintText
	jr .done
.notCaught
	ld a, [wd728]
	rra
	ld b, BANK(UnNerfPrintCouldMove)
	ld de, UnNerfPrintCouldMove
	jr nc, .far
	set EV_PENDING_BIT, [hl]
	inc hl
	ld a, [wPartyCount]
	ld b, a
	ld a, [wNumInBox]
	add b
	xor [hl]
	and 1 << EV_PARITY_BIT
	xor [hl]
	ld [hl], a
	ld a, $ff
	ld [wBattleResult], a
	ld a, MEW
	ld [wCurOpponent], a
	ld a, TRUCK_LEVEL
	ld [wCurEnemyLVL], a
	ld b, BANK(UnNerfPrintMoved)
	ld de, UnNerfPrintMoved
.far
	ld h, d
	ld l, e
	call Bankswitch
.done
	jp TextScriptEnd

.JustATruckText:
	db $00, "ただの　ふるい　トラックだ", $57

SECTION "Un-Nerf Truck Hint", ROMX[FREE_HINT], BANK[FREE_HINT_BANK]

UnNerfPrintCouldMove:
	ld hl, .CouldMoveText
	jp PrintText

.CouldMoveText:
	db $00, "ふるい　トラックが　ある"
	db $51, "かいりきで　おせば"
	db $4f, "うしろを　しらべられそうだ", $57

SECTION "Un-Nerf Oak Stub", ROMX[OAK_STUB_ADDR + 6], BANK[OAK_STUB_BANK]
	dw UnNerfOakBank7

SECTION "Un-Nerf Lab Faint Site", ROM0[LAB_FAINT_SITE]
	jp z, UnNerfOakLabFaintCheck

SECTION "Un-Nerf Oak Home", ROM0[FREE_HOME2]

UnNerfOakLabFaintCheck:
	ld a, [wNumHoFTeams]
	and a
	jp z, LAB_NO_FAINT
	jp LAB_FAINT_CHECK

UnNerfOakAsk:
	call PrintText
	ld b, OAK_STUB_BANK
	ld hl, YesNoChoice
	jp Bankswitch
UnNerfOakHomeEnd:
	ASSERT UnNerfOakHomeEnd <= $4000

SECTION "Un-Nerf Oak Main", ROMX[FREE_OAKMAIN], BANK[FREE_OAKMAIN_BANK]

UnNerfOakMain:
	ld a, [wNumHoFTeams]
	and a
	jr z, .done
	ld hl, .AskText
	call UnNerfOakAsk
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .done
	ld b, BANK(UnNerfOakStart)
	ld hl, UnNerfOakStart
	call Bankswitch
.done
	jp TextScriptEnd

.AskText:
	db $00, "わしと　しょうぶ　するかね？", $57
UnNerfOakMainEnd:
	ASSERT UnNerfOakMainEnd <= $8000

SECTION "Un-Nerf Oak Start", ROMX[FREE_OAKSTART], BANK[FREE_OAKSTART_BANK]

UnNerfOakStart:
	ld a, OPP_PROF_OAK
	ld [wCurOpponent], a
	ld a, [wPlayerStarter]
	sub CHARMANDER
	cp 2
	jr c, .party
	ld a, -1
.party
	add 2
	ld [wTrainerNo], a
	ld b, BANK(UnNerfOakWin)
	ld hl, UnNerfOakWin
	jp Bankswitch
UnNerfOakStartEnd:
	ASSERT UnNerfOakStartEnd <= $8000

SECTION "Un-Nerf Oak Win", ROMX[FREE_OAKWIN], BANK[FREE_OAKWIN_BANK]

UnNerfOakWin:
	ld hl, wd72d
	set 6, [hl]
	set 7, [hl]
	ld hl, .DefeatText
	ld d, h
	ld e, l
	jp SaveEndBattleTextPointers

.DefeatText:
	db $08
	ld b, BANK(UnNerfOakDefeatTextFar)
	ld hl, UnNerfOakDefeatTextFar
	jp Bankswitch
UnNerfOakWinEnd:
	ASSERT UnNerfOakWinEnd <= $8000

SECTION "Un-Nerf Wild Site", ROMX[REPEL_SITE_ADDR], BANK[REPEL_SITE_BANK]
	ld b, BANK(UnNerfWildHook)
	ld hl, UnNerfWildHook
	call Bankswitch
	jr c, WILD_CANT
	jr WILD_WILL
	nop
	nop
	nop
	nop
	nop
	nop

SECTION "Un-Nerf Party Stat Exp Site", ROMX[PARTY_STATEXP_ADDR], BANK[PARTY_STATEXP_BANK]
	ld b, BANK(UnNerfPartyStatExp)
	ld hl, UnNerfPartyStatExp
	call Bankswitch

SECTION "Un-Nerf Box Stat Exp Site", ROMX[BOX_STATEXP_ADDR], BANK[BOX_STATEXP_BANK]
	ld b, BANK(UnNerfBoxStatExp)
	ld hl, UnNerfBoxStatExp
	call Bankswitch

SECTION "Un-Nerf Map Load Site 1", ROM0[LTBM_CALL1 + 1]
	dw UnNerfLoadTileBlockMap

SECTION "Un-Nerf Map Load Site 2", ROM0[LTBM_CALL2 + 1]
	dw UnNerfLoadTileBlockMap

SECTION "Un-Nerf Rate Site", ROMX[RATE_SITE_ADDR], BANK[RATE_SITE_BANK]
	ld b, BANK(UnNerfEncounterRate)
	ld hl, UnNerfEncounterRate
	call Bankswitch
	ld a, l
	jr c, RATE_CAN
	jr RATE_INDOOR
	nop
	nop
	nop
	nop
	nop
	nop
	nop
	nop
UnNerfRateSiteEnd:
	ASSERT UnNerfRateSiteEnd == RATE_INDOOR

SECTION "Un-Nerf Warp Landing Site", ROMX[LDWP_CALL_ADDR + 1], BANK[LDWP_CALL_BANK]
	dw UnNerfLoadDestWarp

SECTION "Un-Nerf SS Anne Check City", ROMX[SSANNE_CHECK_CITY_ADDR], BANK[SSANNE_CHECK_CITY_BANK]
	call UnNerfSSAnneLeft
	nop
	nop

SECTION "Un-Nerf SS Anne Check Sailor", ROMX[SSANNE_CHECK_SAILOR_ADDR], BANK[SSANNE_CHECK_SAILOR_BANK]
	call UnNerfSSAnneLeft
	nop
	nop

SECTION "Un-Nerf SS Anne Check Gambler", ROMX[SSANNE_CHECK_GAMBLER_ADDR], BANK[SSANNE_CHECK_GAMBLER_BANK]
	call UnNerfSSAnneLeft
	nop
	nop

SECTION "Un-Nerf Hidden Map", ROMX[HIDDEN_MAP_6F_ADDR], BANK[HIDDEN_MAP_6F_BANK]
	db LANCES_ROOM

SECTION "Un-Nerf Hidden Object", ROMX[HIDDEN_OBJ_6F_ADDR], BANK[HIDDEN_OBJ_6F_BANK]
	db HIDDEN_ELIXER_Y, HIDDEN_ELIXER_X

SECTION "Un-Nerf Hidden Coord", ROMX[HIDDEN_COORD_6F_ADDR], BANK[HIDDEN_COORD_6F_BANK]
	db LANCES_ROOM, HIDDEN_ELIXER_Y, HIDDEN_ELIXER_X

SECTION "Un-Nerf Oaks Lab Script Pointer", ROMX[OAKS_LAB_NOOP_ENTRY_ADDR], BANK[OAKS_LAB_NOOP_ENTRY_BANK]
	dw UnNerfOakLabScript

SECTION "Un-Nerf Map Entry Site", ROM0[MTV_SITE]
	ld b, BANK(UnNerfMapEntry)
	ld hl, UnNerfMapEntry

SECTION "Un-Nerf Wild Data Site", ROM0[LOADWILD_SITE]
	ld hl, UnNerfLoadWildData
	ld b, BANK(UnNerfLoadWildData)

SECTION "Un-Nerf Roof Bag Full Site", ROMX[ROOF_BAGFULL_ADDR], BANK[ROOF_BAGFULL_BANK]
	jp UnNerfRoofBagFull
	nop
	nop
	nop

SECTION "Un-Nerf Init Battle Site", ROMX[IBC_SITE_ADDR], BANK[IBC_SITE_BANK]
	call UnNerfInitBattleSpecies

SECTION "Un-Nerf Bills House Hidden Objects", ROMX[FREE_TEXTS], BANK[FREE_TEXTS_BANK]

UnNerfBillsHouseHiddenObjects:
	db BILLS_PC_Y, BILLS_PC_X, SPRITE_FACING_UP, BILLS_PC_BANK
	dw BILLS_PC_ADDR
	db BILLS_CAPSULE_Y, BILLS_CAPSULE_LEFT_X, SPRITE_FACING_UP, BANK(UnNerfBillsCapsule)
	dw UnNerfBillsCapsule
	db BILLS_CAPSULE_Y, BILLS_CAPSULE_RIGHT_X, SPRITE_FACING_UP, BANK(UnNerfBillsCapsule)
	dw UnNerfBillsCapsule
	db $ff

SECTION "Un-Nerf Bills House Hidden Pointer", ROMX[BILLS_HIDDEN_PTR_ADDR], BANK[BILLS_HIDDEN_PTR_BANK]
	dw UnNerfBillsHouseHiddenObjects

SECTION "Un-Nerf Flag Action Site", ROMX[FLAG_ACTION_ADDR], BANK[FLAG_ACTION_BANK]
	jp UnNerfFlagGuard

SECTION "Un-Nerf Mon Header Site", ROM0[MON_HEADER_DONE]
	call UnNerfHeaderFix
	nop
	nop
	nop

SECTION "Un-Nerf Bank 20", ROMX[$4000], BANK[$20]

UnNerfBattleMovesFar:
	ld a, PREDEF_WRITE_MON_MOVES
	call Predef
	ld a, [wIsInBattle]
	cp 2
	ret nc
	cp 1
	jr nz, .newYork
	call UnNerfTableBattle
	jr nz, .newYork
	ld a, [wEnemyMonSpecies2]
	call UnNerfFindSideGrassSet
	jp nc, UnNerfSideGrassBattle
	ld a, [wEnemyMonSpecies2]
	call UnNerfFindGlitch
	jp nc, UnNerfGlitchBattle
.newYork
	ld de, wEnemyMonMoves
	ld a, [wEnemyMonDVs + 1]
	ld c, a
	jr UnNerfSpecialMove

UnNerfAddMonMovesFar:
	push de
	ld a, PREDEF_WRITE_MON_MOVES
	call Predef
	pop de
	call UnNerfTableBattle
	jr nz, .newYork
	ld a, [wcf91]
	call UnNerfFindSideGrassSet
	jp nc, UnNerfCopyMoves
	ld a, [wcf91]
	call UnNerfFindGlitch
	jr c, .newYork
	inc hl
	ld a, [hl]
	jp UnNerfGlitchMoves
.newYork
	ld hl, 20
	add hl, de
	ld c, [hl]
UnNerfSpecialMove:
	bit 0, c
	ret z
	ld a, [wcf91]
	ld b, a
	ld a, c
	swap a
	and 3
	inc a
	ld c, a
	push de
	ld d, 0
.restart
	ld hl, .Table
.scan
	ld a, [hli]
	inc a
	jr z, .end
	dec a
	cp b
	ld a, [hli]
	jr nz, .scan
	ld d, a
	dec c
	jr nz, .scan
	ld c, d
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
.end
	ld a, d
	and a
	jr nz, .restart
	pop de
	ret

.Table:
INCLUDE "table.inc"

UnNerfSideGrassBattle:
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
	ret nz
	ld a, [wEnemyMonMaxHP]
	ld [wEnemyMonHP], a
	ld a, [wEnemyMonMaxHP + 1]
	ld [wEnemyMonHP + 1], a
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
	ld a, [RATE_TILE]
	jr z, .water
	ld c, a
	ld a, [wGrassTile]
	cp c
	jr z, .yes
	and a
	ret
.water
	cp WATER_TILE
	jr z, .yes
	and a
	ret
.yes
	scf
	ret

UnNerfEncounterRate:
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
	ld hl, RATE_TILE
	ld c, [hl]
	ld a, [wGrassTile]
	cp c
	ld a, [wGrassRate]
	jr z, .yes
	ld a, WATER_TILE
	cp c
	ld a, [wWaterRate]
	jr z, .yes
	and a
	ret
.yes
	ld l, a
	scf
	ret

UnNerfWildHook:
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

UnNerfPartyStatExp:
	call UnNerfStatExpValue
	ld b, NUM_STATS * 2
.loop
	inc de
	ld [de], a
	dec b
	jr nz, .loop
	ret

UnNerfBoxStatExp:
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

UnNerfMapBlocks:
	ld a, [wNumHoFTeams]
	and a
	ret z
	ld a, [wCurMap]
	ld c, a
	ld hl, UnNerfBlockEdits
.map
	ld a, [hli]
	cp $ff
	jr z, .warps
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
.warps
	ld hl, UnNerfRamWarps
.wmap
	ld a, [hli]
	cp $ff
	ret z
	cp c
	ld a, [hli]
	ld b, a
	ld a, [hli]
	ld e, a
	jr z, .wfound
	add a
	add a
	ld e, a
	ld d, 0
	add hl, de
	jr .wmap
.wfound
	ld a, [wNumberOfWarps]
	cp b
	jr z, .wwrite
	sub e
	cp b
	ret nz
.wwrite
	ld a, b
	add e
	ld [wNumberOfWarps], a
	ld a, b
	add a
	add a
	push hl
	ld hl, wWarpEntries
	add l
	ld l, a
	ld a, 0
	adc h
	ld h, a
	ld d, h
	ld a, l
	pop hl
	ld c, e
	ld e, a
	ld a, c
	add a
	add a
	ld b, a
.wcopy
	ld a, [hli]
	ld [de], a
	inc de
	dec b
	jr nz, .wcopy
	ret

UnNerfDockShip:
	ld a, [wNumHoFTeams]
	and a
	jr z, .native
	ld hl, wUnNerfEventByte
	bit EV_SS_ANNE_LEFT_BIT, [hl]
	ret nz
	ld a, [hl]
	or (1 << EV_SS_ANNE_LEFT_BIT) | (1 << EV_STARTED_WALKING_BIT) | (1 << EV_WALKED_OUT_BIT)
	ld [hl], a
	ret
.native
	ld b, BANK(UnNerfDockRemoveShip)
	ld hl, UnNerfDockRemoveShip
	jp Bankswitch

UnNerfCabinLanding:
	ld a, [wNumHoFTeams]
	and a
	ret z
	ld a, [wCurMap]
	ld b, a
	ld hl, UnNerfRamWarpLandings
.loop
	ld a, [hli]
	cp $ff
	jr z, .no
	cp b
	ld a, [hli]
	jr nz, .skip
	cp e
	jr nz, .skip
	push de
	ld de, wCurrentTileBlockMapViewPointer
	ld c, 4
.copy
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .copy
	pop de
	scf
	ret
.skip
	inc hl
	inc hl
	inc hl
	inc hl
	jr .loop
.no
	and a
	ret

UnNerfOakLabScriptFar:
	ld hl, wTrainerClass
	ld a, [wIsInBattle]
	inc a
	jr nz, .notLost
	ld [hl], a
	ret
.notLost
	ld a, [hl]
	cp PROF_OAK
	ret nz
	xor a
	ld [hl], a
	ld hl, wCurMapTextPtr
	ld a, [hli]
	ld h, [hl]
	ld l, a
	push hl
	ld hl, UnNerfOakLabTextPointers - 2 * (UNNERF_OAK_TEXT_ID - 1)
	call .setTextPtr
	ld a, UNNERF_OAK_TEXT_ID
	ldh [hSpriteIndexOrTextID], a
	call DisplayTextID
	pop hl
.setTextPtr
	ld a, l
	ld [wCurMapTextPtr], a
	ld a, h
	ld [wCurMapTextPtr + 1], a
	ret

UnNerfOakDefeatTextFar:
	ld b, RATING_BANK
	ld de, RATING_140_149
	ld hl, UnNerfPrintTextDE
	call Bankswitch
	ld hl, UnNerfPromptEnd
	ret

UnNerfMaxDVs:
	db $ff, $ff

UnNerfShinyDVs:
	db $fa, $aa

INCLUDE "postgame_tables.inc"

UnNerfSideGrassSets:
INCLUDE "side_grass_table.inc"
UnNerfSideGrassSetsEnd:
	ASSERT UnNerfSideGrassSetsEnd - UnNerfSideGrassSets == NUM_SIDE_GRASS_SETS * 5 + 1

UnNerfMapEntry:
	ld b, MTV_BANK
	ld hl, MTV_ADDR
	call Bankswitch
	ld a, [wNumHoFTeams]
	and a
	ret z
	ld a, [wCurMap]
	ld c, a
	ld hl, UnNerfBallList
.list
	ld a, [hli]
	cp $ff
	jr z, .regen
	cp c
	ld a, [hli]
	ld b, a
	ld a, [hli]
	jr nz, .list
	ld e, a
	push hl
	ld hl, wMissableObjectList
.end
	ld a, [hli]
	inc a
	jr z, .append
	inc hl
	jr .end
.append
	dec hl
	ld a, b
	ld [hli], a
	ld a, e
	ld [hli], a
	ld [hl], $ff
	pop hl
	jr .list
.regen
	ld a, [wd72e]
	bit 5, a
	ret nz
	ld hl, UnNerfRegenToggles
	ld de, wMissableObjectFlags
	call UnNerfRegenApply
	ld hl, UnNerfRegenEvents
	ld de, wEventFlags
	call UnNerfRegenApply
	ld hl, UnNerfRegenEventsHigh
	ld de, wEventFlags + $100
	call UnNerfRegenApply
	ld a, c
	cp ROUTE_22
	ret nz
	ld hl, wMissableObjectFlags + HS_ROUTE_22_RIVAL_2 / 8
	set HS_ROUTE_22_RIVAL_2 % 8, [hl]
	ret

UnNerfRegenApply:
	ld a, [hli]
	cp $ff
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
	jr UnNerfRegenApply
.skip
	inc hl
	inc hl
	jr UnNerfRegenApply

UnNerfLoadWildData:
	call UnNerfBallMapLoad
	ld hl, LOADWILD_ADDR
	ld b, LOADWILD_BANK
	jp Bankswitch

UnNerfBallMapLoad:
	ld a, [wNumHoFTeams]
	and a
	ret z
	ld a, [wCurMap]
	ld c, a
	ld hl, UnNerfBallTexts
	call UnNerfApplyWrites
	ld a, [wd72e]
	bit 5, a
	ret nz
	ld hl, UnNerfBallSprites
.row
	ld a, [hli]
	cp $ff
	ret z
	cp c
	ld a, [hli]
	ld b, [hl]
	inc hl
	jr nz, .skip
	ld e, a
	ld a, [wNumSprites]
	cp e
	ret nz
	jr UnNerfWriteList
.skip
	ld a, b
	add a
	add b
	ld e, a
	ld d, 0
	add hl, de
	jr .row

UnNerfApplyWrites:
	ld a, [hli]
	cp $ff
	ret z
	ld b, [hl]
	inc hl
	cp c
	jr z, UnNerfWriteList
	ld a, b
	add a
	add b
	ld e, a
	ld d, 0
	add hl, de
	jr UnNerfApplyWrites

UnNerfWriteList:
	ld a, [hli]
	ld e, a
	ld a, [hli]
	ld d, a
	ld a, [hli]
	ld [de], a
	dec b
	jr nz, UnNerfWriteList
	ret

INCLUDE "regen_tables.inc"

UnNerfFindGlitch:
	ld b, a
	ld hl, UnNerfGlitchMons
.loop
	ld a, [hl]
	cp $ff
	scf
	ret z
	cp b
	ret z
	inc hl
	inc hl
	inc hl
	inc hl
	jr .loop

UnNerfGlitchOwned:
	push hl
	inc hl
	inc hl
	ld a, [hli]
	ld c, [hl]
	inc c
	dec c
	jr z, .always
	ld hl, wPokedexOwned
	add l
	ld l, a
	jr nc, .noCarry
	inc h
.noCarry
	ld a, [hl]
	and c
	pop hl
	ret
.always
	pop hl
	or 1
	ret

UnNerfGlitchPick:
	ld hl, UnNerfGlitchMons
	ld d, 0
.count
	ld a, [hl]
	cp $ff
	jr z, .counted
	call UnNerfGlitchOwned
	jr z, .notOwned
	inc d
.notOwned
	ld bc, GLITCH_ROW_SIZE
	add hl, bc
	jr .count
.counted
	ld a, d
	and a
	jr z, .none
.roll
	push de
	call Random
	pop de
	and GLITCH_PICK_MASK
	cp d
	jr nc, .roll
	ld e, a
	ld hl, UnNerfGlitchMons
.find
	call UnNerfGlitchOwned
	jr z, .next
	ld a, e
	and a
	jr z, .found
	dec e
.next
	ld bc, GLITCH_ROW_SIZE
	add hl, bc
	jr .find
.found
	ld a, [hl]
	ld [wcf91], a
	ld [wEnemyMonSpecies2], a
	ld a, SIDE_GRASS_LEVEL
	ld [wCurEnemyLVL], a
	and a
	ret
.none
	scf
	ret

UnNerfGlitchMoves:
	push de
	push af
	ld hl, wMonHMoves
	call UnNerfCopyMoves
	pop af
	pop de
	ld c, a
	ld a, [wcf91]
	push af
	ld a, c
	ld [wcf91], a
	ld a, PREDEF_WRITE_MON_MOVES
	call Predef
	pop af
	ld [wcf91], a
	ret

UnNerfGlitchBattle:
	inc hl
	ld a, [hl]
	ld de, wEnemyMonMoves
	call UnNerfGlitchMoves
	jp UnNerfSideGrassBattle.dvs

UnNerfGlitchWild:
	ld a, [wCurOpponent]
	and a
	ret nz
	ld a, [wCurEnemyLVL]
	cp SIDE_GRASS_LEVEL
	jr nz, .no
	call UnNerfAreaLookupPos
	ret nc
	ld bc, AREA_KIND
	add hl, bc
	bit LIST_GLITCH_BIT, [hl]
	jr z, .no
	scf
	ret
.no
	and a
	ret

UnNerfPartyKnowsFly:
	ld a, [wPartyCount]
	and a
	ret z
	ld c, a
	ld hl, wPartyMon1Moves
.mon
	ld b, NUM_MOVES
	push hl
.move
	ld a, [hli]
	cp FLY
	jr z, .yes
	dec b
	jr nz, .move
	pop hl
	ld de, PARTYMON_STRUCT_LENGTH
	add hl, de
	dec c
	jr nz, .mon
	and a
	ret
.yes
	pop hl
	scf
	ret

UnNerfBillsCapsule:
	ld a, [BILLS_EVENT_ADDR]
	bit BILLS_EVENT_BIT, a
	ret z
	ld a, [wNumHoFTeams]
	and a
	ret z
	call UnNerfPartyKnowsFly
	ret nc
	call EnableAutoTextBoxDrawing
	ld a, UNNERF_BILLS_TEXT_ID
	ldh [hSpriteIndexOrTextID], a
	ld hl, UnNerfBillsTextPointers - 2 * (UNNERF_BILLS_TEXT_ID - 1)
	call SetMapTextPointer
	ld hl, wTextPredefFlag
	set 0, [hl]
	call DisplayTextID
	call RestoreMapTextPointer
	ld a, [wCurrentMenuItem]
	and a
	ret nz
	ld b, BILLS_PC_BANK
	ld hl, BILLS_CELL_SEPARATOR
	call Bankswitch
	ld a, ROUTE_14
	ld [wLastMap], a
	ld a, LAST_MAP
	ldh [hWarpDestinationMap], a
	ld a, GLITCH_CITY_WARP
	ld [wDestinationWarpID], a
	ld hl, wd72d
	set BIT_WARP_FROM_CUR_SCRIPT, [hl]
	ret

UnNerfBillsTextPointers:
	dw UnNerfBillsText

UnNerfBillsText:
	db $08
	ld b, BILLS_MONITOR_TEXT_BANK
	ld de, BILLS_MONITOR_TEXT
	ld hl, UnNerfPrintTextDE
	call Bankswitch
	call YesNoChoice
	ld a, 1
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	jp TextScriptEnd

INCLUDE "glitch_tables.inc"

UnNerfMissingNoFar:
	ld a, [wNumHoFTeams]
	and a
	ret z
	ld a, [wd0b5]
	cp MISSINGNO_INDEX
	ret nz
	ld hl, UnNerfMissingNoHeader
	ld de, wMonHIndex
	ld c, MISSINGNO_HEADER_SIZE
.copy
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .copy
	ret

INCLUDE "missingno_tables.inc"


UnNerfPrintMoved:
	ld hl, .MovedText
	jp PrintText

.MovedText:
	db $00, "トラックの　うしろから"
	db $4f, "なにかが　とびだしてきた！", $57

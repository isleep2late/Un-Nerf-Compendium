INCLUDE "charmap_jp.asm"
INCLUDE "addrs.inc"

DEF NUM_MOVES EQU 4
DEF MEW EQU $15
DEF TRUCK_LEVEL EQU 5
DEF EV_SS_ANNE_LEFT_BIT EQU 2
DEF EV_PENDING_BIT EQU 6
DEF EV_CAUGHT_BIT EQU 7
DEF EV_PARITY_BIT EQU 0

SECTION "Un-Nerf Home", ROM0[FREE_HOME]

UnNerfBattleMoves:
	ld a, PREDEF_WRITE_MON_MOVES
	call Predef
	ld a, [wIsInBattle]
	dec a
	ret nz
	ld de, wEnemyMonMoves
	ld a, [wEnemyMonDVs + 1]
	ld c, a
	jr UnNerfSpecialMove

UnNerfAddMonMoves:
	push de
	ld a, PREDEF_WRITE_MON_MOVES
	call Predef
	pop de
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
	ld b, BANK(UnNerfDockRemoveShip)
	ld hl, UnNerfDockRemoveShip
	jp Bankswitch

VermilionDockTruckText:
	db $08
	ld b, BANK(VermilionDockTruckTextAsm)
	ld hl, VermilionDockTruckTextAsm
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

SECTION "Un-Nerf Truck Mew Text", ROMX[FREE_TEXTS], BANK[FREE_TEXTS_BANK]

UnNerfPrintMoved:
	ld hl, .MovedText
	jp PrintText

.MovedText:
	db $00, "トラックの　うしろから"
	db $4f, "なにかが　とびだしてきた！", $57

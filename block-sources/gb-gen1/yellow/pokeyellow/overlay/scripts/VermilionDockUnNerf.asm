UnNerfDock_Script:
	call EnableAutoTextBoxDrawing
	ld hl, wCurrentMapScriptFlags
	bit BIT_CUR_MAP_LOADED_1, [hl]
	res BIT_CUR_MAP_LOADED_1, [hl]
	call nz, UnNerfDockRemoveShip
	CheckEvent EVENT_UNNERF_TRUCK_MEW_PENDING
	jr z, .done
	ld a, [wBattleResult]
	cp $ff
	jr z, .done
	push af
	ResetEvent EVENT_UNNERF_TRUCK_MEW_PENDING
	pop af
	cp $2
	jr nz, .done
	ld a, [wEnemyMonSpecies2]
	cp MEW
	jr nz, .done
	call UnNerfDockCountParity
	ld b, a
	CheckEvent EVENT_UNNERF_TRUCK_MEW_PARITY
	ld a, 0
	jr z, .gotOld
	inc a
.gotOld
	cp b
	jr z, .done
	SetEvent EVENT_UNNERF_CAUGHT_TRUCK_MEW
.done
	jp VermilionDock_ScriptResume

UnNerfDockCountParity:
	ld a, [wPartyCount]
	ld b, a
	ld a, [wBoxCount]
	add b
	and 1
	ret

UnNerfDockRemoveShip:
	ld a, [wNumHoFTeams]
	and a
	jr z, .native
	CheckEvent EVENT_SS_ANNE_LEFT
	ret nz
	SetEvents EVENT_SS_ANNE_LEFT, EVENT_WALKED_PAST_GUARD_AFTER_SS_ANNE_LEFT, EVENT_STARTED_WALKING_OUT_OF_DOCK, EVENT_WALKED_OUT_OF_DOCK
	ret
.native
	CheckEvent EVENT_SS_ANNE_LEFT
	ret z
	ld a, 1
	ld [wNumberOfWarps], a
	hlowcoord 5, 1, VERMILION_DOCK_WIDTH
	ld a, $1
	call .row
	hlowcoord 5, 2, VERMILION_DOCK_WIDTH
	ld a, $d
	call .row
	farjp RedrawMapView

.row
	ld [hli], a
	ld [hli], a
	ld [hli], a
	ld [hl], a
	ret

VermilionDockTruckText:
	text_asm
	CheckEvent EVENT_UNNERF_CAUGHT_TRUCK_MEW
	ld hl, .JustATruckText
	jr nz, .print
	ld a, [wStatusFlags1]
	bit BIT_STRENGTH_ACTIVE, a
	ld hl, .CouldMoveText
	jr z, .print
	SetEvent EVENT_UNNERF_TRUCK_MEW_PENDING
	call UnNerfDockCountParity
	jr z, .even
	SetEvent EVENT_UNNERF_TRUCK_MEW_PARITY
	jr .parityDone
.even
	ResetEvent EVENT_UNNERF_TRUCK_MEW_PARITY
.parityDone
	ld a, $ff
	ld [wBattleResult], a
	ld a, MEW
	ld [wCurOpponent], a
	ld a, 5
	ld [wCurEnemyLevel], a
	ld hl, .MovedText
.print
	call PrintText
	jp TextScriptEnd

.JustATruckText:
	text "It's just an old"
	line "truck."
	done

.CouldMoveText:
	text "An old truck."

	para "It might take"
	line "some STRENGTH to"
	cont "check behind it."
	done

.MovedText:
	text "Something jumped"
	line "out from behind"
	cont "the truck!"
	done

VermilionDock_Object:
	db $f

	def_warp_events
	warp_event 14,  0, LAST_MAP, 6
	warp_event 14,  2, SS_ANNE_1F, 2

	def_bg_events
	bg_event 20,  0, TEXT_VERMILIONDOCK_TRUCK
	bg_event 21,  0, TEXT_VERMILIONDOCK_TRUCK

	def_object_events

	def_warps_to VERMILION_DOCK

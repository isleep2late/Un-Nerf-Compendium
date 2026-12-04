UnNerfLabBallSprite:
	ld a, [wCurMap]
	cp OAKS_LAB
	ret nz
	ld a, [wNumSprites]
	cp UNNERF_LAB_BALL_SPRITE - 1
	ret nz
	inc a
	ld [wNumSprites], a
	ld hl, .Object
	ld a, [hli]
	ld [wSpriteStateData1 + UNNERF_LAB_BALL_SPRITE * $10 + SPRITESTATEDATA1_PICTUREID], a
	ld de, wSpriteStateData2 + UNNERF_LAB_BALL_SPRITE * $10 + SPRITESTATEDATA2_MAPY
	ld a, [hli]
	ld [de], a
	inc e
	ld a, [hli]
	ld [de], a
	inc e
	ld a, [hli]
	ld [de], a
	ld a, [hli]
	ldh [hLoadSpriteTemp1], a
	ld a, [hl]
	ldh [hLoadSpriteTemp2], a
	ld bc, (UNNERF_LAB_BALL_SPRITE - 1) * 2
	call LoadSprite
	ld a, [wSpriteStateData2 + OAKSLAB_EEVEE_POKE_BALL * $10 + SPRITESTATEDATA2_IMAGEBASEOFFSET]
	ld [wSpriteStateData2 + UNNERF_LAB_BALL_SPRITE * $10 + SPRITESTATEDATA2_IMAGEBASEOFFSET], a
	ret

.Object:
	db SPRITE_POKE_BALL, 3 + 4, 6 + 4, STAY, NONE, UNNERF_LAB_BALL_TEXT_ID

UnNerfClefairyBall:
	ld a, $1
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	CheckEvent EVENT_GOT_STARTER
	jr nz, .offer
	ld a, [wOaksLabCurScript]
	cp SCRIPT_OAKSLAB_RIVAL_TAKES_POKEBALL
	ld hl, TextScriptEnd
	ret nc
	ld hl, OaksLabEeveePokeBallText.printBall
	ret
.offer
	ld a, CLEFAIRY
	call DisplayPokedex
	ld hl, .Text
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .done
	lb bc, CLEFAIRY, 5
	call GivePokemon
	jr nc, .done
	ld a, UNNERF_TOGGLE_CLEFAIRY_BALL
	ld [wToggleableObjectIndex], a
	predef HideObject
.done
	ld hl, TextScriptEnd
	ret

.Text:
	text "モンスターボールだ"
	line "ピッピを　とるか？"
	done

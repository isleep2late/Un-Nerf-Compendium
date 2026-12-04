UnNerfStarterBallScript:
	ld hl, wd730
	set 6, [hl]
	predef StarterDex
	ld hl, wd730
	res 6, [hl]
	call ReloadMapData
	ld c, 10
	call DelayFrames
	ld a, [wSpriteIndex]
	cp $2
	ld hl, OaksLabCharmanderText
	jr z, .ask
	cp $3
	ld hl, OaksLabSquirtleText
	jr z, .ask
	ld hl, OaksLabBulbasaurText
.ask
	call PrintText
	ld a, $1
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jp nz, TextScriptEnd
	ld a, [wSpriteIndex]
	push af
	ld a, [wcf91]
	ld b, a
	ld c, 5
	call GivePokemon
	pop bc
	jp nc, TextScriptEnd
	ld a, b
	cp $2
	ld a, HS_STARTER_BALL_1
	jr z, .hide
	ld a, b
	cp $3
	ld a, HS_STARTER_BALL_2
	jr z, .hide
	ld a, HS_STARTER_BALL_3
.hide
	ld [wMissableObjectIndex], a
	predef HideObject
	jp TextScriptEnd

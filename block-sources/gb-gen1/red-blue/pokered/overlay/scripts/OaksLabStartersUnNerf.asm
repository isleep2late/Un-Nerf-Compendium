UnNerfStarterBallScript:
	ld hl, wStatusFlags5
	set BIT_NO_TEXT_DELAY, [hl]
	predef StarterDex
	ld hl, wStatusFlags5
	res BIT_NO_TEXT_DELAY, [hl]
	call ReloadMapData
	ld c, 10
	call DelayFrames
	ld a, [wSpriteIndex]
	cp OAKSLAB_CHARMANDER_POKE_BALL
	ld hl, OaksLabYouWantCharmanderText.Text
	jr z, .ask
	cp OAKSLAB_SQUIRTLE_POKE_BALL
	ld hl, OaksLabYouWantSquirtleText.Text
	jr z, .ask
	ld hl, OaksLabYouWantBulbasaurText.Text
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
	ld a, [wCurPartySpecies]
	ld b, a
	ld c, 5
	call GivePokemon
	pop bc
	jp nc, TextScriptEnd
	ld a, b
	cp OAKSLAB_CHARMANDER_POKE_BALL
	ld a, TOGGLE_STARTER_BALL_1
	jr z, .hide
	ld a, b
	cp OAKSLAB_SQUIRTLE_POKE_BALL
	ld a, TOGGLE_STARTER_BALL_2
	jr z, .hide
	ld a, TOGGLE_STARTER_BALL_3
.hide
	ld [wToggleableObjectIndex], a
	predef HideObject
	jp TextScriptEnd

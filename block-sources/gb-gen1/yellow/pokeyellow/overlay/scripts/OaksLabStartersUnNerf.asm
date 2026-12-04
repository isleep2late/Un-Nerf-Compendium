UnNerfEeveeBallCheck:
	CheckEvent EVENT_GOT_STARTER
	jr nz, .offer
	ld a, [wOaksLabCurScript]
	cp SCRIPT_OAKSLAB_RIVAL_TAKES_POKEBALL
	ret c
	pop af
	jp TextScriptEnd
.offer
	pop af
	ld a, EEVEE
	call DisplayPokedex
	ld hl, .Text
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jp nz, TextScriptEnd
	lb bc, EEVEE, 5
	call GivePokemon
	jp nc, TextScriptEnd
	ld a, TOGGLE_STARTER_BALL_1
	ld [wToggleableObjectIndex], a
	predef HideObject
	jp TextScriptEnd

.Text:
	text "So! You want"
	line "EEVEE?"
	done

OaksLabClefairyPokeBallText:
	text_asm
	CheckEvent EVENT_GOT_STARTER
	jr nz, .offer
	ld a, [wOaksLabCurScript]
	cp SCRIPT_OAKSLAB_RIVAL_TAKES_POKEBALL
	jp nc, TextScriptEnd
	ld hl, .BallText
	call PrintText
	jp TextScriptEnd
.offer
	ld a, CLEFAIRY
	call DisplayPokedex
	ld hl, .Text
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jp nz, TextScriptEnd
	lb bc, CLEFAIRY, 5
	call GivePokemon
	jp nc, TextScriptEnd
	ld a, UNNERF_TOGGLE_CLEFAIRY_BALL
	ld [wToggleableObjectIndex], a
	predef HideObject
	jp TextScriptEnd

.BallText:
	text_far _OaksLabThatsAPokeball
	text_end

.Text:
	text "So! You want"
	line "CLEFAIRY?"
	done

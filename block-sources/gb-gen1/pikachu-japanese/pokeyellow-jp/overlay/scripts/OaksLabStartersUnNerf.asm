UnNerfEeveeBall:
	ld a, $1
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	CheckEvent EVENT_GOT_STARTER
	jr nz, .offer
	ld a, [wOaksLabCurScript]
	cp SCRIPT_OAKSLAB_RIVAL_TAKES_POKEBALL
	ccf
	ret c
	CheckEvent EVENT_OAK_ASKED_TO_CHOOSE_MON
	ret
.offer
	ld a, EEVEE
	call DisplayPokedex
	ld hl, .Text
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .done
	lb bc, EEVEE, 5
	call GivePokemon
	jr nc, .done
	ld a, TOGGLE_STARTER_BALL_1
	ld [wToggleableObjectIndex], a
	predef HideObject
.done
	scf
	ret

.Text:
	text "モンスターボールだ"
	line "イーブイを　とるか？"
	done

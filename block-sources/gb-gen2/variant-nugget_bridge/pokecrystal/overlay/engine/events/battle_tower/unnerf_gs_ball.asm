UnNerfGSBallGate:
	ld a, [sGSBallFlag]
	cp GS_BALL_AVAILABLE
	ret z
	push af
	ld de, EVENT_BEAT_ELITE_FOUR
	ld b, CHECK_FLAG
	call EventFlagAction
	ld a, c
	and a
	jr nz, .available
	pop af
	ret

.available
	pop af
	ld a, GS_BALL_AVAILABLE
	ret

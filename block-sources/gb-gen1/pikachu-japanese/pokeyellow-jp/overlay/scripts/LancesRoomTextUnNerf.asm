UnNerfLanceTextPointers:
	ld a, [wNumHoFTeams]
	and a
	jp z, EnableAutoTextBoxDrawing
	ld hl, wCurMapTextPtr
	ld a, LOW(UnNerfLancesRoom_TextPointers)
	ld [hli], a
	ld [hl], HIGH(UnNerfLancesRoom_TextPointers)
	jp EnableAutoTextBoxDrawing

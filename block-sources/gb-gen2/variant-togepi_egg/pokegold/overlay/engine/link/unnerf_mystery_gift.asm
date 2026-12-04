UnNerfMysteryGiftDraw::
	ld a, [wPlayerID]
	ld b, a
	ld a, [wPlayerID + 1]
	ld c, a
	push bc
	call Random
	and 1
	jr z, .item
	ld a, c
	ld c, b
	ld b, a
	farcall StageDataForMysteryGift.RandomSample
	ld c, a
	farcall MysteryGiftGetDecoration
	push bc
	ld a, c
	call GetDecorationID
	ld b, CHECK_FLAG
	call DecorationFlagAction
	ld a, c
	pop bc
	and a
	jr nz, .item
	push bc
	call SetSpecificDecorationFlag
	pop bc
	call GetDecorationName_c
	ld hl, wStringBuffer1
	ld de, wStringBuffer4
	ld bc, STRING_BUFFER_LENGTH
	call CopyBytes
	pop bc
	xor a
	ld [wScriptVar], a
	ret

.item
	pop bc
	farcall StageDataForMysteryGift.RandomSample
	ld c, a
	farcall MysteryGiftGetItem
	ld a, c
	ld [wScriptVar], a
	ret

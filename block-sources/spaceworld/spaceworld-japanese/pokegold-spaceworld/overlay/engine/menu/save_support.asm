SaveSupportStart:

CheckSaveFileValid::
	ld a, BANK(sOptions)
	call OpenSRAM
	ld a, [sOptions]
	call CloseSRAM
	bit 0, a
	jr z, .none
	call CheckSaveFileChecksum
	jr nz, .none
	ld b, 1
	ld a, 1 << SAVED_FILE_F
	jr .store

.none
	ld b, 2
	ld a, 1 << NEW_FILE_F
.store
	ld [wSaveFileFlags], a
	ret

SaveCurrentBox::
	ld a, BANK(sBox1)
	call OpenSRAM
	ld hl, wBox
	ld de, sBox1
	ld bc, wBoxEnd - wBox
	call CopyBytes
	ld hl, sBox1
	ld bc, wBoxEnd - wBox
	call Checksum
	push af
	ld a, BANK(sBoxChecksum)
	call OpenSRAM
	pop af
	ld [sBoxChecksum], a
	call CloseSRAM
	ret

LoadPokemonDataAndBox::
	call TryLoadPokemonData
	ret c
	ld a, BANK(sBoxChecksum)
	call OpenSRAM
	ld a, [sBoxChecksum]
	ldh [hChecksum], a
	ld a, BANK(sBox1)
	call OpenSRAM
	ld hl, sBox1
	ld bc, wBoxEnd - wBox
	call Checksum
	ld b, a
	ldh a, [hChecksum]
	cp b
	jr nz, .empty
	ld hl, sBox1
	ld de, wBox
	ld bc, wBoxEnd - wBox
	call CopyBytes
	jr .done

.empty
	ld hl, wBoxCount
	xor a
	ld [hli], a
	dec a
	ld [hl], a
.done
	call CloseSRAM
	call CopyMapPartial
	ld a, [wMapAttributesBank]
	ld hl, CopyAndReadHeaders
	call FarCall_hl
	and a
	ret

SaveSupportEnd:

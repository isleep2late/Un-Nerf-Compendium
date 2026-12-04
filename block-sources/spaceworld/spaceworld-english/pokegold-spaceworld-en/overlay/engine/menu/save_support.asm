INCLUDE "constants.asm"

DEF sOptions EQU $a600
DEF sBox1 EQU $a000
DEF sBoxChecksum EQU $bffc
DEF BANK_sOptions EQU 0
DEF BANK_sBox1 EQU 2
DEF BANK_sBoxChecksum EQU 3
DEF wSaveFileFlags EQU $ce60
DEF wBox EQU $da83
DEF wBoxEnd EQU $dfcb
DEF hChecksum EQU $ff8a
DEF Checksum EQU $43a7
DEF CheckSaveFileChecksum EQU $468d
DEF TryLoadPokemonData EQU $46dc
DEF SAVED_FILE_F EQU 0
DEF NEW_FILE_F EQU 1

SECTION "engine/menu/save_support.asm@SaveMenu text 1", ROMX

	dw WouldYouLikeToSaveTheGameText_EN

SECTION "engine/menu/save_support.asm@SaveMenu text 2", ROMX

	dw AlreadyASaveFileText_EN

SECTION "engine/menu/save_support.asm@SaveMenu text 3", ROMX

	dw AnotherSaveFileText_EN

SECTION "engine/menu/save_support.asm@SaveMenu text 4", ROMX

	dw SavedTheGameText_EN

SECTION "engine/menu/save_support.asm@Save screen menu data", ROMX

	dw SaveScreenMenuData_EN

SECTION "engine/menu/save_support.asm@SaveMenu flags", ROMX

	ld a, 1 << SAVED_FILE_F
	ld [wSaveFileFlags], a

SECTION "engine/menu/save_support.asm@SaveMenu box", ROMX

	call SaveCurrentBox

SECTION "engine/menu/save_support.asm@TryLoadSaveFile box", ROMX

	call LoadPokemonDataAndBox

SECTION "engine/menu/save_support.asm@Link save box", ROMX

	dw SaveCurrentBox

SECTION "engine/menu/save_support.asm@Save Support", ROMX

SaveSupportStart:

CheckSaveFileValid::
	ld a, BANK_sOptions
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
	ld a, BANK_sBox1
	call OpenSRAM
	ld hl, wBox
	ld de, sBox1
	ld bc, wBoxEnd - wBox
	call CopyBytes
	ld hl, sBox1
	ld bc, wBoxEnd - wBox
	call Checksum
	push af
	ld a, BANK_sBoxChecksum
	call OpenSRAM
	pop af
	ld [sBoxChecksum], a
	call CloseSRAM
	ret

LoadPokemonDataAndBox::
	call TryLoadPokemonData
	ret c
	ld a, BANK_sBoxChecksum
	call OpenSRAM
	ld a, [sBoxChecksum]
	ldh [hChecksum], a
	ld a, BANK_sBox1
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
	ld hl, wBox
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

WouldYouLikeToSaveTheGameText_EN:
	text "Would you like to"
	line "save the game?"
	done

SavedTheGameText_EN:
	text "<PLAYER> saved"
	line "the game!"
	done

AlreadyASaveFileText_EN:
	text "There is already a"
	line "save file. Is it"
	cont "OK to overwrite?"
	done

AnotherSaveFileText_EN:
	text "There is another"
	line "save file. Is it"
	cont "OK to overwrite?"
	done

SaveScreenMenuData_EN:
	db STATICMENU_PLACE_TITLE
	db 4
	db "PLAYER <PLAYER>@"
	db "BADGES@"
	db "#DEX@"
	db "TIME@"
	db 6
	db "TEST@"

SaveSupportTextEnd:

DEF UNNERF_NUM_CRIES EQU $26

; rst vectors (unused)

SECTION "rst0", ROM0[$0000]
	rst $38

UnNerfSpriteDimA::
	call ReadNextInputByte
	push de
	ld e, a
	jr UnNerfSpriteDimA2

	ds $08 - @, 0 ; unused

SECTION "rst8", ROM0[$0008]
IF DEF(UNC_REMATCH)
; UNC REMATCH battle trampoline ($0008-$001F; these rst vectors are unused)
UncRematchCritStub::
	ld [wUncRematchScratch], a
	ld e, 2
	jr UncRematchBattleFar
	ds $10 - @, 0
ELSE
	rst $38

	ds $10 - @, 0 ; unused
ENDC

SECTION "rst10", ROM0[$0010]
IF DEF(UNC_REMATCH)
UncRematchVictoryStub::
	ld e, 1
	jr UncRematchBattleFar
UncRematchEnemyMonStub::
	ld e, 0
	jr UncRematchBattleFar
	ds $18 - @, 0
ELSE
	rst $38

	ds $18 - @, 0 ; unused
ENDC

SECTION "rst18", ROM0[$0018]
IF DEF(UNC_REMATCH)
UncRematchBattleFar:
	ld hl, UncRematchBattleDispatch
	ld b, BANK(UncRematchBattleDispatch)
	jp Bankswitch
	ds $20 - @, 0
ELSE
	rst $38

	ds $20 - @, 0 ; unused
ENDC

SECTION "rst20", ROM0[$0020]
IF DEF(UNC_REMATCH)
; UNC REMATCH far-text print ($0020-$0037): a = bank, hl = text; the zero
; padding between the parts is nop
UncRematchFarPrintHome::
	ld b, a
	ldh a, [hLoadedROMBank]
	push af
	ld a, b
	ldh [hLoadedROMBank], a
	ds $28 - @, 0
ELSE
	rst $38

	ds $28 - @, 0 ; unused
ENDC

SECTION "rst28", ROM0[$0028]
IF DEF(UNC_REMATCH)
	ld [rROMB], a
	call PrintText
	ds $30 - @, 0
ELSE
	rst $38

	ds $30 - @, 0 ; unused
ENDC

SECTION "rst30", ROM0[$0030]
IF DEF(UNC_REMATCH)
	pop af
	ldh [hLoadedROMBank], a
	ld [rROMB], a
	ret
	ds $38 - @, 0
ELSE
	rst $38

	ds $38 - @, 0 ; unused
ENDC

SECTION "rst38", ROM0[$0038]
IF DEF(_REV0)
	jp $F080 ; invalid jump to echo RAM (unused)
ELSE
	rst $38
ENDC

	ds $3b - @, 0
UnNerfCrySound::
	ld b, a
	add a
	add b
	jr UnNerfCrySound2
	ds $40 - @, 0


; Game Boy hardware interrupts

SECTION "vblank", ROM0[$0040]
	jp VBlank
UnNerfCrySound2:
	add CRY_SFX_START
	ret

	ds $48 - @, 0 ; unused

SECTION "lcd", ROM0[$0048]
	jp LCDC

UnNerfSpriteDimA4:
	ld a, e
	pop de
	ret

	ds $50 - @, 0 ; unused

SECTION "timer", ROM0[$0050]
	jp Timer

UnNerfSpriteDimA3:
	call Bankswitch
	jr UnNerfSpriteDimA4

	ds $58 - @, 0 ; unused

SECTION "serial", ROM0[$0058]
	jp Serial

	ds $60 - @, 0 ; unused

SECTION "joypad", ROM0[$0060]
	reti

UnNerfSpriteDimA2:
	ld b, BANK(UnNerfSpriteDimPJ)
	ld hl, UnNerfSpriteDimPJ
	jr UnNerfSpriteDimA3

	ds $68 - @, 0 ; unused

SECTION "Header", ROM0[$0100]

Start::
; Nintendo requires all Game Boy ROMs to begin with a nop ($00) and a jp ($C3)
; to the starting address.
	nop
	jp Init

; The Game Boy cartridge header data is patched over by rgbfix.
; This makes sure it doesn't get used for anything else.

	ds $0150 - @

ENDSECTION

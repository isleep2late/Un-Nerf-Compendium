DEF UNNERF_NUM_CRIES EQU $26

; rst vectors (unused)

SECTION "rst0", ROM0[$0000]
	rst $38

UnNerfLoadTileBlockMap::
	call LoadTileBlockMap
	ld b, BANK(UnNerfMapBlocks)
	jr UnNerfLoadTileBlockMapFar

	ds $08 - @, 0 ; unused

SECTION "rst8", ROM0[$0008]
	rst $38

UnNerfLoadTileBlockMapFar:
	ld hl, UnNerfMapBlocks
	jp Bankswitch

	ds $10 - @, 0 ; unused

SECTION "rst10", ROM0[$0010]
	rst $38

UnNerfDimFar::
	push de
	ld e, a
	ld hl, UnNerfClampDim
	jr UnNerfDimFar2

	ds $18 - @, 0 ; unused

SECTION "rst18", ROM0[$0018]
	rst $38

UnNerfDimFar2:
	ld b, BANK(UnNerfClampDim)
	call Bankswitch
	jr UnNerfDimFar3

	ds $20 - @, 0 ; unused

SECTION "rst20", ROM0[$0020]
	rst $38

UnNerfDimFar3:
	ld a, e
	pop de
	ret

	ds $28 - @, 0 ; unused

SECTION "rst28", ROM0[$0028]
	rst $38

UnNerfSpriteDimA::
	call ReadNextInputByte
	jr UnNerfDimFar

	ds $30 - @, 0 ; unused

SECTION "rst30", ROM0[$0030]
	rst $38

UnNerfSpriteDimB::
	ld a, [wMonHSpriteDim]
	jr UnNerfDimFar

	ds $38 - @, 0 ; unused

SECTION "rst38", ROM0[$0038]
	rst $38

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

	ds $50 - @, 0 ; unused

SECTION "timer", ROM0[$0050]
	jp Timer

	ds $58 - @, 0 ; unused

SECTION "serial", ROM0[$0058]
	jp Serial

	ds $60 - @, 0 ; unused

SECTION "joypad", ROM0[$0060]
	reti


SECTION "Header", ROM0[$0100]

Start::
; Nintendo requires all Game Boy ROMs to begin with a nop ($00) and a jp ($C3)
; to the starting address.
	nop
	jp _Start

; The Game Boy cartridge header data is patched over by rgbfix.
; This makes sure it doesn't get used for anything else.

	ds $0150 - @

ENDSECTION

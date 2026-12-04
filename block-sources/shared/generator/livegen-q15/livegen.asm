; livegen.asm - in-game hackmons team generator for the Game Boy games (Gens 1-2), RGBDS / SM83.
; Same algorithm and seed stream as livegen.c (SPEC.md); reads the same table blob (tables/<game>.lgt).
; Gens 1-2 only: the blob's natures / abilities / tera parts do not exist there and are not handled here.
; Table counts must be < 255 (Red/Blue/Yellow: 81 species, 74 moves; Gold/Silver/Crystal: 138, 104).
;
; Call:  HL = table blob (visible in the same ROMX bank as this code), DE = request block (36 bytes in WRAM,
;        layout in livegen.h; the caller writes the 32-bit seed at +8 from the game's own RNG).
; Return: A = members written (1-6), $FE bad table (also: not Gen 1-2, or 255+ species/moves), $FD bad request. Members in wLGOut (40 bytes each).
; Clobbers all registers. No stack data beyond return addresses and short push/pop pairs.
; Assembled and linked on the build PC; NOT executed (no emulator run under the BUILD GATE method).

MACRO ldhl_w
	ld a, [\1]
	ld l, a
	ld a, [\1 + 1]
	ld h, a
ENDM

MACRO sthl_w
	ld a, l
	ld [\1], a
	ld a, h
	ld [\1 + 1], a
ENDM

DEF SP_ROLE EQU 12

; WRAM placement (458 bytes, livegen's only RAM besides <= 16 bytes of stack; it never touches the game's RAM,
; HRAM or I/O). The ROM lane chooses where it lives when it assembles this file:
;   default                      a floating WRAM0 section (rgblink puts it in free WRAM0)
;   -DLG_WRAM_ADDR=$xxxx         fixed at that WRAM0 address (a scratch area the battle-setup code does not use)
;   -DLG_WRAM_UNION="name"       overlaid on the game's own SECTION UNION "name" (battle-setup scratch space)
IF DEF(LG_WRAM_ADDR)
SECTION "LiveGen WRAM", WRAM0[LG_WRAM_ADDR]
ELIF DEF(LG_WRAM_UNION)
SECTION UNION LG_WRAM_UNION, WRAM0
ELSE
SECTION "LiveGen WRAM", WRAM0
ENDC
wLGOut:: ds 240
wLGTab: ds 2
wLGReq: ds 2
wLGSp: ds 2
wLGMv: ds 2
wLGChart: ds 2
wLGSe: ds 2
wLGTid: ds 2
wLGItems: ds 2
wLGExtra: ds 2
wLGOutPtr: ds 2
wLGEv: ds 2
wLGKey: ds 2
wLGSeed: ds 4
wLGTmp: ds 4
wLGX: ds 3
wLGDiv: ds 3
wLGUsedT: ds 3
wLGCov: ds 3
wLGWeak: ds 3
wLGG: ds 3
wLGGW: ds 3
wLGUsedP: ds 3
wLGBestV: ds 3
wLGUsed: ds 18
wLGTitems: ds 6
wLGPrim: ds 32
wLGOpts: ds 24
wLGChosen: ds 4
wLGMTy: ds 2
wLGMStab: ds 3
wLGCls: ds 2
wLGGen: db
wLGFlags: db
wLGNt: db
wLGIv: db
wLGNsp: db
wLGNmv: db
wLGNdmg: db
wLGNmem: db
wLGNused: db
wLGNtitems: db
wLGPk: db
wLGPt: db
wLGNomew: db
wLGStrong: db
wLGRole: db
wLGPrimcap: db
wLGWin: db
wLGWant: db
wLGPos: db
wLGK: db
wLGI: db
wLGI2: db
wLGMewtwo: db
wLGMew: db
wLGSize: db
wLGTheme: db
wLGPartner: db
wLGGen1d: db
wLGPoolN: db
wLGLoop: db
wLGLoopS: db
wLGJ: db
wLGN: db
wLGNeed: db
wLGSprite: db
wLGSt1: db
wLGSt2: db
wLGTmpIdx: db
wLGMSp: db
wLGMShown: db
wLGMFlags: db
wLGRoleM: db
wLGStatus: db
wLGNatt: db
wLGNch: db
wLGAtk: db
wLGSpa: db
wLGBest: db
wLGMi: db
wLGMi2: db
wLGMvT: db
wLGMode: db
wLGCurT: db
wLGT2: db
wLGAtt: db
wLGUp: db
wLGDown: db
wLGGain: db
wLGNo: db
wLGAllAtk: db
wLGLim: db
wLGAvId: db
wLGAv: db
wLGNh: db
wLGNtl: db
wLGCid: db
wLGLv: db
wLGStatI: db
wLGVal: ds 192
wLGMvTy: ds 96
wLGGainT: ds 24
wLGVcOn: db
wLGVi: db
wLGPc: ds 144
wLGPcV: db
wLGEnd:

SECTION "LiveGen", ROMX

; ───────────────────────────── entry ─────────────────────────────
LG_Generate::
	sthl_w wLGTab
	ld a, e
	ld [wLGReq], a
	ld a, d
	ld [wLGReq + 1], a
	ld a, [hl+]
	cp $4C
	jp nz, .badtab
	ld a, [hl+]
	cp $47
	jp nz, .badtab
	ld a, [hl+]
	cp $54
	jp nz, .badtab
	ld a, [hl+]
	cp $31
	jp nz, .badtab
	ld a, [hl+]
	ld [wLGGen], a
	cp 3
	jp nc, .badtab		; Gens 1-2 tables only (no natures/abilities/tera here)
	ld a, [hl+]
	ld [wLGFlags], a
	ld a, [hl+]
	ld [wLGNt], a
	ld a, [hl+]
	ld [wLGIv], a
	ld a, [hl+]
	ld [wLGEv], a
	ld a, [hl+]
	ld [wLGEv + 1], a
	ld a, [hl+]
	ld [wLGNsp], a
	inc a
	jp z, .badtab		; counts are 8-bit here: 255 species or more is refused
	ld a, [hl+]
	and a
	jp nz, .badtab
	ld a, [hl+]
	ld [wLGNmv], a
	inc a
	jp z, .badtab
	ld a, [hl+]
	and a
	jp nz, .badtab
	ld a, [hl]
	ld [wLGNdmg], a
	ld a, 16
	call TabPtr
	sthl_w wLGSp
	ld a, 18
	call TabPtr
	sthl_w wLGMv
	ld a, 20
	call TabPtr
	sthl_w wLGChart
	ld a, 22
	call TabPtr
	sthl_w wLGSe
	ld a, 24
	call TabPtr
	sthl_w wLGTid
	ld a, 26
	call TabPtr
	sthl_w wLGItems
	ld a, 30
	call TabPtr
	sthl_w wLGExtra
	xor a
	ld [wLGPcV], a
	ld [wLGNmem], a
	ld [wLGNused], a
	ld [wLGNtitems], a
	ld hl, wLGPrim
	ld b, 32
.zp
	ld [hl+], a
	dec b
	jr nz, .zp
	ld a, $FF
	ld [wLGMewtwo], a
	ld [wLGMew], a
	ld a, [wLGFlags]
	bit 7, a
	jr z, .nog1
	ldhl_w wLGExtra
	ld a, [hl+]
	ld [wLGMewtwo], a
	inc hl
	ld a, [hl]
	ld [wLGMew], a
.nog1
	; seed (0 -> $6C8E9CF5)
	ldhl_w wLGReq
	ld de, 8
	add hl, de
	ld de, wLGSeed
	ld bc, $0400
.sd
	ld a, [hl+]
	ld [de], a
	inc de
	or c
	ld c, a
	dec b
	jr nz, .sd
	ld a, c
	and a
	jr nz, .seedok
	ld hl, wLGSeed
	ld a, $F5
	ld [hl+], a
	ld a, $9C
	ld [hl+], a
	ld a, $8E
	ld [hl+], a
	ld a, $6C
	ld [hl], a
.seedok
	; warm-up: 8 outputs thrown away for every seed (C: lg_generate), after the 0 -> $6C8E9CF5 replacement
	ld a, 8
.warm
	push af
	call Next32
	pop af
	dec a
	jr nz, .warm
	ld a, 3
	call ReqByte
	ld [wLGSize], a
	and a
	jr z, .badreq
	cp 7
	jr nc, .badreq
	ld a, 1
	call ReqByte
	call TypeIndex
	cp $FE
	jr z, .badreq
	ld [wLGTheme], a
	ld a, 2
	call ReqByte
	call TypeIndex
	cp $FE
	jr nz, .pk
	ld a, $FF
.pk
	ld [wLGPartner], a
	ld a, 4
	call ReqByte
	and 1
	ld b, a
	ld a, [wLGFlags]
	rlca
	and 1
	and b
	ld [wLGGen1d], a
	xor a
	call ReqByte
	cp 1
	jp z, LGFacility
	ld a, [wLGTheme]
	cp $FF
	jp z, LGMixed
	jp LGThemed
.badtab
	ld a, $FE
	ret
.badreq
	ld a, $FD
	ret

; ───────────────────────────── team kinds ─────────────────────────────
LGFacility:
	ld b, 2
	ld c, $FF
	ld de, $00FF
	call Sel
	call SetupPool
	xor a
	ld [wLGLoop], a
.l
	ld a, [wLGSize]
	ld b, a
	ld a, [wLGLoop]
	cp b
	jr z, .d
	call Pick
	cp $FF
	jr z, .d
	ld c, 0
	call OwnMember
	ld hl, wLGLoop
	inc [hl]
	jr .l
.d
	ld a, [wLGNmem]
	ret

LGThemed:
	ld b, 0
	ld a, [wLGTheme]
	ld c, a
	ld de, 30
	call Sel
	call SetupPool
	xor a
	ld [wLGLoop], a
.l
	ld a, [wLGSize]
	ld b, a
	ld a, [wLGLoop]
	cp b
	jr z, .fill
	ld e, a
	ld d, 0
	ld hl, Plan
	add hl, de
	ld a, [hl]
	ld [wLGRole], a
	ld a, $FF
	call Scan
	and a
	jr nz, .pick
	ld [wLGRole], a
.alt
	ld a, $FF
	call Scan
	and a
	jr nz, .pick
	ld a, [wLGRole]
	inc a
	ld [wLGRole], a
	cp 4
	jr nz, .alt
	jr .fill
.pick
	call Pick
	ld [wLGTmpIdx], a
	ld a, [wLGGen]
	cp 2
	jr c, .f0
	ld a, [wLGPoolN]
	cp 6
	jr nc, .f0
	ld a, [wLGTmpIdx]
	ld c, 3
	call SpField
	cp $FF
	jr z, .f0
	ld c, 4
	jr .f
.f0
	ld c, 0
.f
	ld a, [wLGTmpIdx]
	call OwnMember
	ld hl, wLGLoop
	inc [hl]
	jr .l
.fill
	ld a, $FF
	ld [wLGRole], a
	ld a, [wLGSize]
	ld b, a
	ld a, [wLGNmem]
	cp b
	jr nc, .done
	ld a, [wLGGen1d]
	and a
	jp nz, DisguiseFill
	jp OffTypeFill
.done
	ld a, [wLGNmem]
	ret

OffTypeFill:
	ld a, [wLGNmem]
	ld b, a
	ld a, [wLGSize]
	sub b
	ld [wLGNeed], a
	add a, 4
	ld e, a
	ld d, 0
	ld b, 1
	ld a, [wLGTheme]
	ld c, a
	call Sel
	call SetupPool
	xor a
	ld [wLGLoop], a
.l
	ld a, [wLGNeed]
	ld b, a
	ld a, [wLGLoop]
	cp b
	jr z, .d
	call Pick
	cp $FF
	jr z, .d
	ld [wLGMSp], a
	ld [wLGMShown], a
	call MarkUsed
	ld a, 2
	ld [wLGMFlags], a
	ld a, [wLGTheme]
	ld [wLGMStab], a
	ld a, [wLGMSp]
	ld c, 2
	call SpField
	ld [wLGMTy], a
	ld [wLGMStab + 1], a
	ld a, [wLGMSp]
	ld c, 3
	call SpField
	ld [wLGMTy + 1], a
	ld [wLGMStab + 2], a
	call BuildMember
	ld hl, wLGLoop
	inc [hl]
	jr .l
.d
	ld a, [wLGNmem]
	ret

DisguiseFill:
	xor a
	ld [wLGJ], a
.l
	ld a, [wLGSize]
	ld b, a
	ld a, [wLGNmem]
	cp b
	jp nc, .d
	ld a, [wLGJ]
	cp 6
	jp nc, .d
	; tier 0: unused fully evolved species of the theme type
	ld b, 0
	ld a, [wLGTheme]
	ld c, a
	ld de, $01FF
	call Sel
	xor a
	ld [wLGStrong], a
	call Pick
	ld [wLGSprite], a
	cp $FF
	jr nz, .have
	; tier 1: the partner type, without the theme type
	ld a, [wLGTheme]
	ld b, a
	ld a, [wLGPartner]
	cp $FF
	jr z, .t2
	cp b
	jr z, .t2
	ld c, a
	ld b, 0
	ld de, $01FF
	call Sel
	xor a
	ld [wLGStrong], a
	ld a, $FF
	call PTScan
	and a
	jr z, .t2
	call RandBelow
	call PTScan
	ld [wLGSprite], a
	jr .have
.t2
	ld b, 2
	ld c, $FF
	ld de, $01FF
	call Sel
	xor a
	ld [wLGStrong], a
	call Pick
	ld [wLGSprite], a
.have
	ld a, [wLGJ]
	and 1
	ld a, [wLGMewtwo]
	jr z, .b
	ld a, [wLGMew]
.b
	ld [wLGMSp], a
	ld a, [wLGSprite]
	cp $FF
	jr nz, .s
	ld a, [wLGMSp]
	ld [wLGSprite], a
.s
	ld [wLGMShown], a
	call DisguiseOther
	ld [wLGMTy + 1], a
	ld [wLGMStab + 1], a
	ld a, [wLGTheme]
	ld [wLGMTy], a
	ld [wLGMStab], a
	ld a, $FF
	ld [wLGMStab + 2], a
	ld a, 1
	ld [wLGMFlags], a
	ld a, [wLGSprite]
	call MarkUsed
	call BuildMember
	ld hl, wLGJ
	inc [hl]
	jp .l
.d
	ld a, [wLGNmem]
	ret

; a = other battle type of a disguise (partner if the sprite has it, else the sprite's non-theme type, else partner)
DisguiseOther:
	ld a, [wLGSprite]
	ld c, 2
	call SpField
	ld [wLGSt1], a
	ld a, [wLGSprite]
	ld c, 3
	call SpField
	ld [wLGSt2], a
	ld a, [wLGTheme]
	ld b, a
	ld a, [wLGPartner]
	cp $FF
	jr z, .c2
	cp b
	jr z, .c2
	ld c, a
	ld a, [wLGSt1]
	cp c
	jr z, .rp
	ld a, [wLGSt2]
	cp c
	jr z, .rp
.c2
	ld a, [wLGSt1]
	cp b
	ret nz
	ld a, [wLGSt2]
	cp $FF
	jr z, .c4
	cp b
	ret nz
.c4
	ld a, [wLGPartner]
	cp b
	ret nz
	ld a, $FF
	ret
.rp
	ld a, c
	ret

; partner-tier scan: in pool, without the theme type, not used. a = want ($FF = count)
PTScan:
	ld [wLGWant], a
	xor a
	ld [wLGK], a
	ld [wLGI], a
.l
	ld a, [wLGI]
	ld b, a
	ld a, [wLGNsp]
	cp b
	jr z, ScanEnd
	ld a, b
	call InPool
	jr nc, .n
	ld a, [wLGTheme]
	ld c, a
	ld a, [wLGI]
	call HasType
	jr c, .n
	ld a, [wLGI]
	call IsUsed
	jr c, .n
	ld a, [wLGWant]
	ld b, a
	ld a, [wLGK]
	cp b
	jr z, ScanFound
	inc a
	ld [wLGK], a
.n
	ld hl, wLGI
	inc [hl]
	jr .l

ScanFound:
	ld a, [wLGI]
	ret
ScanEnd:
	ld a, [wLGWant]
	cp $FF
	ld a, [wLGK]
	ret z
	ld a, $FF
	ret

LGMixed:
	ld a, [wLGSize]
	ld [wLGN], a
	ld a, [wLGGen1d]
	and a
	jr z, .n
	ld a, 2
	call RandBelow
	inc a
	ld b, a
	ld a, [wLGSize]
	cp b
	jr c, .n
	ld a, b
	ld [wLGN], a
.n
	ld b, 2
	ld c, $FF
	ld a, [wLGGen1d]
	ld d, a
	ld e, 40
	call Sel
	call SetupPool
	xor a
	ld [wLGLoop], a
.l
	ld a, [wLGN]
	ld b, a
	ld a, [wLGLoop]
	cp b
	jr z, .rf
	ld a, 1
	ld [wLGPrimcap], a
	ld a, $FF
	call Scan
	and a
	jr nz, .pc
	ld [wLGPrimcap], a
.pc
	call Pick
	cp $FF
	jr z, .rf
	ld [wLGTmpIdx], a
	ld c, 2
	call SpField
	ld e, a
	ld d, 0
	ld hl, wLGPrim
	add hl, de
	inc [hl]
	ld a, [wLGTmpIdx]
	ld c, 0
	call OwnMember
	ld hl, wLGLoop
	inc [hl]
	jr .l
.rf
	xor a
	ld [wLGPrimcap], a
	ld a, [wLGGen1d]
	and a
	jp nz, RivalFill
	ld a, [wLGNmem]
	ret

RivalFill:
	xor a
	ld [wLGUsedP], a
	ld [wLGUsedP + 1], a
	ld [wLGUsedP + 2], a
	ld [wLGI2], a
.u
	ld a, [wLGNmem]
	ld b, a
	ld a, [wLGI2]
	cp b
	jr z, .ud
	ld e, a
	ld d, 0
	ld hl, wLGUsed
	add hl, de
	ld a, [hl]
	ld c, 2
	call SpField
	ld hl, wLGUsedP
	call SetBit24
	ld hl, wLGI2
	inc [hl]
	jr .u
.ud
	xor a
	ld [wLGJ], a
.l
	ld a, [wLGSize]
	ld b, a
	ld a, [wLGNmem]
	cp b
	jp nc, .d
	ld a, [wLGJ]
	cp 6
	jp nc, .d
	ld a, $FF
	call RivScan
	and a
	jr z, .any
	call RandBelow
	call RivScan
	jr .gs
.any
	call RivNr
	call RandBelow
	call RivAt
.gs
	ld [wLGSprite], a
	ld a, $FF
	call FreeTypeScan
	and a
	jr z, .anyt
	call RandBelow
	call FreeTypeScan
	jr .ga
.anyt
	ld a, [wLGNt]
	call RandBelow
.ga
	ld [wLGMTy], a
	ld [wLGMStab], a
	ld hl, wLGUsedP
	call SetBit24
	ld a, [wLGNt]
	dec a
	call RandBelow
	ld b, a
	ld a, [wLGMTy]
	ld c, a
	ld a, b
	cp c
	jr c, .bb
	inc a
.bb
	ld [wLGMTy + 1], a
	ld [wLGMStab + 1], a
	ld a, $FF
	ld [wLGMStab + 2], a
	ld a, [wLGJ]
	and 1
	ld a, [wLGMewtwo]
	jr z, .b2
	ld a, [wLGMew]
.b2
	ld [wLGMSp], a
	ld a, [wLGSprite]
	ld [wLGMShown], a
	ld a, 1
	ld [wLGMFlags], a
	ld a, [wLGSprite]
	call MarkUsed
	call BuildMember
	ld hl, wLGJ
	inc [hl]
	jp .l
.d
	ld a, [wLGNmem]
	ret

RivScan:
	ld [wLGWant], a
	xor a
	ld [wLGK], a
	ld [wLGI], a
.l
	call RivNr
	ld b, a
	ld a, [wLGI]
	cp b
	jp z, ScanEnd
	call RivAt
	ld [wLGTmpIdx], a
	call IsUsed
	jr c, .n
	ld a, [wLGWant]
	ld b, a
	ld a, [wLGK]
	cp b
	jr z, .f
	inc a
	ld [wLGK], a
.n
	ld hl, wLGI
	inc [hl]
	jr .l
.f
	ld a, [wLGTmpIdx]
	ret

RivNr:
	ldhl_w wLGExtra
	ld de, 4
	add hl, de
	ld a, [hl]
	ret

RivAt:
	add a, a
	add a, 5
	ld e, a
	ld d, 0
	ldhl_w wLGExtra
	add hl, de
	ld a, [hl]
	ret

FreeTypeScan:
	ld [wLGWant], a
	xor a
	ld [wLGK], a
	ld [wLGI], a
.l
	ld a, [wLGNt]
	ld b, a
	ld a, [wLGI]
	cp b
	jp z, ScanEnd
	ld hl, wLGUsedP
	call TestBit24
	jr nz, .n
	ld a, [wLGWant]
	ld b, a
	ld a, [wLGK]
	cp b
	jp z, ScanFound
	inc a
	ld [wLGK], a
.n
	ld hl, wLGI
	inc [hl]
	jr .l

; a = species index, c = member flags
OwnMember:
	ld [wLGMSp], a
	ld [wLGMShown], a
	ld b, a
	ld a, c
	ld [wLGMFlags], a
	ld a, b
	call MarkUsed
	ld a, [wLGMSp]
	ld c, 2
	call SpField
	ld [wLGMTy], a
	ld [wLGMStab], a
	ld a, [wLGMSp]
	ld c, 3
	call SpField
	ld [wLGMTy + 1], a
	ld [wLGMStab + 1], a
	ld a, $FF
	ld [wLGMStab + 2], a
	jp BuildMember

; ───────────────────────────── species selection ─────────────────────────────
; b = pool kind (0 theme, 1 not theme, 2 all), c = pool type, d = no Mewtwo/Mew, e = window ($FF = all)
Sel:
	ld a, b
	ld [wLGPk], a
	ld a, c
	ld [wLGPt], a
	ld a, d
	ld [wLGNomew], a
	ld a, e
	ld [wLGWin], a
	ld a, $FF
	ld [wLGRole], a
	xor a
	ld [wLGPrimcap], a
	ld [wLGPcV], a
	ret

; a = species index -> carry if in the pool (from wLGPc while wLGPcV is set by SetupPool)
InPool:
	ld b, a
IF !DEF(LG_NO_PCACHE)
	ld a, [wLGPcV]
	and a
	jr z, .old
	ld e, b
	ld d, 0
	ld hl, wLGPc
	add hl, de
	ld a, [hl]
	and a
	ret z
	scf
	ret
.old
ENDC
	ld a, [wLGNomew]
	and a
	jr z, .k
	ld a, [wLGMewtwo]
	cp b
	jr z, .no
	ld a, [wLGMew]
	cp b
	jr z, .no
.k
	ld a, [wLGPk]
	cp 2
	jr z, .yes
	ld e, a
	ld a, [wLGPt]
	ld c, a
	ld a, b
	push de
	call HasType
	pop de
	sbc a
	ld d, a
	ld a, e
	and a
	ld a, d
	jr z, .p0
	cpl
.p0
	add a, a
	ret
.no
	and a
	ret
.yes
	scf
	ret

; -> a = pool size; wLGStrong = 1 when 12+ pool species have an attacking base stat of 70+
SetupPool:
	xor a
	ld [wLGPcV], a
	ld [wLGPoolN], a
	ld [wLGK], a
	ld [wLGI], a
.l
	ld a, [wLGI]
	ld b, a
	ld a, [wLGNsp]
	cp b
	jr z, .done
	ld a, b
	call InPool
IF !DEF(LG_NO_PCACHE)
	sbc a
	ld b, a
	ld a, [wLGI]
	cp 144
	jr nc, .nc
	ld e, a
	ld d, 0
	ld hl, wLGPc
	add hl, de
	ld [hl], b
.nc
	ld a, b
	add a, a
ENDC
	jr nc, .next
	ld hl, wLGPoolN
	inc [hl]
	ld a, [wLGI]
	ld c, SP_ROLE
	call SpField
	bit 7, a
	jr z, .next
	ld hl, wLGK
	inc [hl]
.next
	ld hl, wLGI
	inc [hl]
	jr .l
.done
	ld a, [wLGK]
	cp 12
	ld a, 0
	jr c, .ns
	inc a
.ns
	ld [wLGStrong], a
IF !DEF(LG_NO_PCACHE)
	ld a, [wLGNsp]
	cp 145
	ld a, 0
	jr nc, .nv
	inc a
.nv
	ld [wLGPcV], a
ENDC
	ld a, [wLGPoolN]
	ret

; a = want ($FF = count) -> a = species index / count / $FF
Scan:
	ld [wLGWant], a
	xor a
	ld [wLGPos], a
	ld [wLGK], a
	ld [wLGI], a
.l
	ld a, [wLGI]
	ld b, a
	ld a, [wLGNsp]
	cp b
	jp z, ScanEnd
	ld a, [wLGWin]
	ld c, a
	ld a, [wLGPos]
	cp c
	jp nc, ScanEnd
	ld a, b
	call InPool
	jr nc, .next
	ld a, [wLGStrong]
	and a
	jr z, .s
	ld a, [wLGI]
	ld c, SP_ROLE
	call SpField
	bit 7, a
	jr z, .next
.s
	ld hl, wLGPos
	inc [hl]
	ld a, [wLGI]
	call IsUsed
	jr c, .next
	ld a, [wLGRole]
	cp $FF
	jr z, .r
	ld b, a
	ld a, [wLGI]
	ld c, SP_ROLE
	push bc
	call SpField
	pop bc
	and 3
	cp b
	jr nz, .next
.r
	ld a, [wLGPrimcap]
	and a
	jr z, .p
	ld a, [wLGI]
	ld c, 2
	call SpField
	ld e, a
	ld d, 0
	ld hl, wLGPrim
	add hl, de
	ld a, [hl]
	cp 2
	jr nc, .next
.p
	ld a, [wLGWant]
	ld b, a
	ld a, [wLGK]
	cp b
	jp z, ScanFound
	inc a
	ld [wLGK], a
.next
	ld hl, wLGI
	inc [hl]
	jr .l

Pick:
	ld a, $FF
	call Scan
	and a
	jr z, .none
	call RandBelow
	jp Scan
.none
	ld a, $FF
	ret

; a = species index -> carry if used or excluded by the request
IsUsed:
	ld c, a
	ld a, [wLGNused]
	and a
	jr z, .ex
	ld b, a
	ld hl, wLGUsed
.l
	ld a, [hl+]
	cp c
	jr z, .yes
	dec b
	jr nz, .l
.ex
	ld a, 6
	push bc
	call ReqByte
	pop bc
	cp 7
	jr c, .nok
	ld a, 6
.nok
	and a
	jr z, .no
	ld b, a
	ld a, c
	push bc
	call SpRec
	pop bc
	ld a, [hl+]
	ld e, a
	ld d, [hl]
	push de
	ldhl_w wLGReq
	ld de, 12
	add hl, de
	pop de
.l2
	ld a, [hl+]
	cp e
	jr nz, .n1
	ld a, [hl]
	cp d
	jr z, .yes
.n1
	inc hl
	dec b
	jr nz, .l2
.no
	and a
	ret
.yes
	scf
	ret

MarkUsed:
	ld c, a
	ld a, [wLGNused]
	cp 18
	ret nc
	ld e, a
	inc a
	ld [wLGNused], a
	ld d, 0
	ld hl, wLGUsed
	add hl, de
	ld [hl], c
	ret

; a = species index, c = type -> carry if the species has the type
HasType:
	ld b, a
	ld a, c
	cp $FF
	jr z, .no
	ld a, b
	push bc
	call SpRec
	pop bc
	inc hl
	inc hl
	ld a, [hl+]
	cp c
	jr z, .yes
	ld a, [hl]
	cp c
	jr z, .yes
.no
	and a
	ret
.yes
	scf
	ret

; ───────────────────────────── one member ─────────────────────────────
BuildMember:
	ld a, [wLGNmem]
	ld l, a
	ld h, 0
	add hl, hl
	add hl, hl
	add hl, hl
	ld d, h
	ld e, l
	add hl, hl
	add hl, hl
	add hl, de
	ld de, wLGOut
	add hl, de
	sthl_w wLGOutPtr
	ld b, 40
	xor a
.z
	ld [hl+], a
	dec b
	jr nz, .z
	ld [wLGNch], a
	ld [wLGUsedT], a
	ld [wLGUsedT + 1], a
	ld [wLGUsedT + 2], a
	ld [wLGCov], a
	ld [wLGCov + 1], a
	ld [wLGCov + 2], a
	call Next32
	ld a, [wLGSeed + 2]
	ld [wLGKey], a
	ld a, [wLGSeed + 3]
	ld [wLGKey + 1], a
	ld a, [wLGMSp]
	call SpRec
	ld de, 5
	add hl, de
	ld a, [hl]
	ld [wLGAtk], a
	inc hl
	inc hl
	ld a, [hl]
	ld [wLGSpa], a
	ld de, 5
	add hl, de
	ld a, [hl]
	and 3
	ld [wLGRoleM], a
	ld e, a
	ld d, 0
	ld hl, RoleCls
	add hl, de
	ld a, [hl]
	ld [wLGCls], a
	ld hl, RoleAlt
	add hl, de
	ld a, [hl]
	ld [wLGCls + 1], a
	; status / setup slot by role
	ld a, $FF
	ld [wLGStatus], a
	ld a, [wLGCls]
	call FindStatus
	jr c, .sdone
	ld a, [wLGCls + 1]
	and a
	jr z, .sdone
	call FindStatus
.sdone
	ld a, [wLGStatus]
	cp $FF
	ld a, 4
	jr z, .na
	dec a
.na
	ld [wLGNatt], a
	; weaknesses of the battle types
	xor a
	ld [wLGWeak], a
	ld [wLGWeak + 1], a
	ld [wLGWeak + 2], a
	ld [wLGI], a
.wl
	ld a, [wLGI]
	ld b, a
	ld a, [wLGNt]
	cp b
	jr z, .wd
	ld a, b
	call WeakTo
	jr nc, .wn
	ld a, [wLGI]
	ld hl, wLGWeak
	call SetBit24
.wn
	ld hl, wLGI
	inc [hl]
	jr .wl
.wd
	xor a
	ld [wLGVcOn], a
IF !DEF(LG_NO_VCACHE)
	ld a, [wLGNdmg]
	cp 97
	jr nc, .vcd
	ld a, [wLGNt]
	cp 25
	jr nc, .vcd
	xor a
	ld [wLGVi], a
.vcl
	ld a, [wLGVi]
	ld b, a
	ld a, [wLGNdmg]
	cp b
	jr z, .vce
	ld a, b
	call JV
	ld b, h
	ld c, l
	ld a, [wLGVi]
	ld e, a
	ld d, 0
	ld hl, wLGMvTy
	add hl, de
	ld a, [wLGMvT]
	ld [hl], a
	ld a, [wLGVi]
	add a, a
	ld e, a
	ld d, 0
	ld hl, wLGVal
	add hl, de
	ld a, c
	ld [hl+], a
	ld [hl], b
	ld hl, wLGVi
	inc [hl]
	jr .vcl
.vce
	ld a, 1
	ld [wLGVcOn], a
.vcd
ENDC
	; 1: best STAB move per stab type
	xor a
	ld [wLGLoopS], a
.stab
	ld a, [wLGLoopS]
	cp 3
	jr z, .cov
	ld b, a
	ld a, [wLGNatt]
	ld c, a
	ld a, [wLGNch]
	cp c
	jr nc, .cov
	ld e, b
	ld d, 0
	ld hl, wLGMStab
	add hl, de
	ld a, [hl]
	cp $FF
	jr z, .snext
	ld [wLGCurT], a
	xor a
	call BestMove
	cp $FF
	jr z, .snext
	call Take
.snext
	ld hl, wLGLoopS
	inc [hl]
	jr .stab
	; 2: coverage
.cov
	ld a, [wLGNatt]
	ld b, a
	ld a, [wLGNch]
	cp b
	jr nc, .fill
	ld a, 1
	call BestMove
	cp $FF
	jr z, .fill
	call Take
	jr .cov
	; 3: fill by value
.fill
	ld a, [wLGNatt]
	ld b, a
	ld a, [wLGNch]
	cp b
	jr nc, .stat
	ld a, 2
	call BestMove
	cp $FF
	jr z, .stat
	call Take
	jr .fill
	; 4: status slot, 5: status fill
.stat
	ld a, [wLGStatus]
	cp $FF
	jr z, .sf
	call AppendChosen
.sf
	ld a, [wLGNdmg]
	ld [wLGMi], a
.sfl
	ld a, [wLGNch]
	cp 4
	jr nc, .write
	ld a, [wLGMi]
	ld b, a
	ld a, [wLGNmv]
	cp b
	jr z, .write
	ld a, b
	call IsChosen
	jr c, .sfn
	ld a, [wLGMi]
	call AppendChosen
.sfn
	ld hl, wLGMi
	inc [hl]
	jr .sfl
.write
	ld a, [wLGMShown]
	call SpRec
	ld a, [hl+]
	ld c, a
	ld b, [hl]
	ldhl_w wLGOutPtr
	ld [hl], c
	inc hl
	ld [hl], b
	ld a, [wLGMSp]
	call SpRec
	ld a, [hl+]
	ld c, a
	ld b, [hl]
	ldhl_w wLGOutPtr
	inc hl
	inc hl
	ld [hl], c
	inc hl
	ld [hl], b
	ld a, [wLGMTy]
	call TypeId
	ld c, a
	ld a, [wLGMTy + 1]
	cp $FF
	jr nz, .t2
	ld a, [wLGMTy]
.t2
	call TypeId
	ld b, a
	ldhl_w wLGOutPtr
	ld de, 4
	add hl, de
	ld [hl], c
	inc hl
	ld [hl], b
	xor a
	ld [wLGI], a
.mv
	ld a, [wLGI]
	cp 4
	jr nc, .mvd
	ld b, a
	ld a, [wLGNch]
	cp b
	jr z, .mvd
	jr c, .mvd
	ld e, b
	ld d, 0
	ld hl, wLGChosen
	add hl, de
	ld a, [hl]
	call MvRec
	ld a, [hl+]
	ld c, a
	ld b, [hl]
	ld a, [wLGI]
	add a, a
	add a, 6
	ld e, a
	ld d, 0
	ldhl_w wLGOutPtr
	add hl, de
	ld [hl], c
	inc hl
	ld [hl], b
	ld hl, wLGI
	inc [hl]
	jr .mv
.mvd
	ldhl_w wLGOutPtr
	ld de, 20
	add hl, de
	ld a, $FF
	ld [hl+], a
	ld [hl+], a
	ld a, [wLGRoleM]
	ld [hl+], a
	ld a, [wLGMFlags]
	ld [hl+], a
	ld a, $FF
	ld [hl+], a
	ld a, [wLGIv]
	ld [hl+], a
	ld a, [wLGEv]
	ld [hl+], a
	ld a, [wLGEv + 1]
	ld [hl], a
	ld a, [wLGMShown]
	ld c, 13
	call SpField
	ld b, a
	ldhl_w wLGOutPtr
	ld de, 38
	add hl, de
	ld [hl], b
	ld a, [wLGFlags]
	and 1
	call nz, ChooseItem
	ld a, [wLGMFlags]
	and 1
	call nz, DisguiseStats
	ld hl, wLGNmem
	inc [hl]
	ret

RoleCls:
	db 1, 2, 3, 4
RoleAlt:
	db 0, 0, 4, 3
Plan:
	db 0, 0, 1, 1, 2, 3
StatFields:
	db 4, 5, 6, 9, 7

; a = status class -> carry and wLGStatus set when the class has a move (pick among its first two)
FindStatus:
	ld [wLGCurT], a
	xor a
	ld [wLGK], a
	ld a, [wLGNdmg]
	ld [wLGMi], a
.c
	ld a, [wLGMi]
	ld b, a
	ld a, [wLGNmv]
	cp b
	jr z, .ce
	ld a, b
	ld c, 4
	call MvField
	ld b, a
	ld a, [wLGCurT]
	cp b
	jr nz, .cn
	ld hl, wLGK
	inc [hl]
.cn
	ld hl, wLGMi
	inc [hl]
	jr .c
.ce
	ld a, [wLGK]
	and a
	ret z
	cp 2
	jr c, .k
	ld a, 2
.k
	call RandBelow
	ld [wLGK], a
	ld a, [wLGNdmg]
	ld [wLGMi], a
.l
	ld a, [wLGMi]
	ld c, 4
	call MvField
	ld b, a
	ld a, [wLGCurT]
	cp b
	jr nz, .nx
	ld a, [wLGK]
	and a
	jr z, .f
	dec a
	ld [wLGK], a
.nx
	ld hl, wLGMi
	inc [hl]
	jr .l
.f
	ld a, [wLGMi]
	ld [wLGStatus], a
	scf
	ret

; a = attacking type -> carry if the member's battle types are weak to it
WeakTo:
	ld [wLGAtt], a
	xor a
	ld [wLGUp], a
	ld [wLGDown], a
	ld a, [wLGMTy]
	call WeakOne
	jr c, .no
	ld a, [wLGMTy + 1]
	call WeakOne
	jr c, .no
	ld a, [wLGDown]
	ld b, a
	ld a, [wLGUp]
	cp b
	jr z, .no
	jr c, .no
	scf
	ret
.no
	and a
	ret

WeakOne:
	cp $FF
	jr z, .ok
	call Eff
	cp 3
	jr z, .imm
	cp 1
	jr nz, .nu
	ld hl, wLGUp
	inc [hl]
.nu
	cp 2
	jr nz, .ok
	ld hl, wLGDown
	inc [hl]
.ok
	and a
	ret
.imm
	scf
	ret

; a = defending type, wLGAtt = attacking type -> a = chart code (0 1x, 1 2x, 2 0.5x, 3 0x)
Eff:
	push af
	ld a, [wLGAtt]
	ld e, a
	ld d, 0
	ld a, [wLGNt]
	ld c, a
	call Mul16x8
	pop af
	ld e, a
	ld d, 0
	add hl, de
	ld a, [wLGChart]
	ld e, a
	ld a, [wLGChart + 1]
	ld d, a
	add hl, de
	ld a, [hl]
	ret

; a = mode (0 STAB of wLGCurT, 1 coverage, 2 fill) -> a = best damaging move index or $FF
BestMove:
	ld [wLGMode], a
	ld a, $FF
	ld [wLGBest], a
	xor a
	ld [wLGBestV], a
	ld [wLGBestV + 1], a
	ld [wLGBestV + 2], a
	ld [wLGMi], a
	ld a, [wLGMode]
	cp 1
	jr nz, .l
	ld a, [wLGVcOn]
	and a
	jr z, .l
	xor a
	ld [wLGVi], a
.gl
	ld a, [wLGVi]
	ld b, a
	ld a, [wLGNt]
	cp b
	jr z, .l
	ld a, b
	call SeRec
	call CovGain
	ld b, a
	ld a, [wLGVi]
	ld e, a
	ld d, 0
	ld hl, wLGGainT
	add hl, de
	ld [hl], b
	ld hl, wLGVi
	inc [hl]
	jr .gl
.l
	ld a, [wLGMi]
	ld b, a
	ld a, [wLGNdmg]
	cp b
	jp z, .done
	ld a, b
	call IsChosen
	jp c, .next
	ld a, [wLGVcOn]
	and a
	jr z, .mf
	ld a, [wLGMi]
	ld e, a
	ld d, 0
	ld hl, wLGMvTy
	add hl, de
	ld a, [hl]
	jr .mt
.mf
	ld a, [wLGMi]
	ld c, 2
	call MvField
.mt
	ld [wLGT2], a
	ld a, [wLGMode]
	and a
	jr nz, .m12
	ld a, [wLGCurT]
	ld b, a
	ld a, [wLGT2]
	cp b
	jp nz, .next
	jr .val
.m12
	cp 1
	jr nz, .val
	ld a, [wLGT2]
	ld hl, wLGUsedT
	call TestBit24
	jp nz, .next
.val
	ld a, [wLGVcOn]
	and a
	jr z, .jv
	ld a, [wLGMi]
	add a, a
	ld e, a
	ld d, 0
	ld hl, wLGVal
	add hl, de
	ld a, [hl+]
	ld h, [hl]
	ld l, a
	jr .gotv
.jv
	ld a, [wLGMi]
	call JV
.gotv
	ld b, 0
	ld a, [wLGMode]
	cp 1
	jr nz, .cmp
	ld a, [wLGVcOn]
	and a
	jr z, .slowg
	push hl
	ld a, [wLGT2]
	ld e, a
	ld d, 0
	ld hl, wLGGainT
	add hl, de
	ld c, [hl]
	pop de
	call Mul16x8
	jr .cmp
.slowg
	push hl
	ld a, [wLGT2]
	call SeRec
	call CovGain
	ld c, a
	pop de
	call Mul16x8
.cmp
	ld a, [wLGBestV + 2]
	cp b
	jr c, .upd
	jr nz, .next
	ld a, [wLGBestV + 1]
	cp h
	jr c, .upd
	jr nz, .next
	ld a, [wLGBestV]
	cp l
	jr nc, .next
.upd
	ld a, l
	ld [wLGBestV], a
	ld a, h
	ld [wLGBestV + 1], a
	ld a, b
	ld [wLGBestV + 2], a
	ld a, [wLGMi]
	ld [wLGBest], a
.next
	ld hl, wLGMi
	inc [hl]
	jp .l
.done
	ld a, [wLGBest]
	ret

; a = damaging move index -> hl = (mr * stat >> 1, x1.5 STAB) * (236 + jitter) >> 8
JV:
	ld [wLGMi2], a
	call MvRec
	inc hl
	inc hl
	ld a, [hl+]
	ld [wLGMvT], a
	ld a, [hl+]
	and a
	ld a, [wLGAtk]
	jr z, .p
	ld a, [wLGSpa]
.p
	ld c, a
	ld a, [hl]
	ld e, a
	ld d, 0
	call Mul16x8
	srl h
	rr l
	ld a, [wLGMvT]
	call IsStab
	jr nc, .ns
	ld d, h
	ld e, l
	srl d
	rr e
	add hl, de
.ns
	push hl
	ld a, [wLGMi2]
	call Jitter
	pop de
	add a, 236
	ld c, a
	push af
	push de
	call Mul16x8
	pop de
	pop af
	jr nc, .nc
	ld a, h
	add a, e
	ld h, a
	ld a, b
	adc a, d
	ld b, a
.nc
	ld l, h
	ld h, b
	ret

; hl = super-effective mask record of a type -> a = 4 + popcount(se & ~cov) + popcount(se & ~cov & weak)
CovGain:
	ld a, [wLGCov]
	cpl
	and [hl]
	ld [wLGG], a
	inc hl
	ld a, [wLGCov + 1]
	cpl
	and [hl]
	ld [wLGG + 1], a
	inc hl
	ld a, [wLGCov + 2]
	cpl
	and [hl]
	ld [wLGG + 2], a
	ld hl, wLGWeak
	ld a, [wLGG]
	and [hl]
	ld [wLGGW], a
	inc hl
	ld a, [wLGG + 1]
	and [hl]
	ld [wLGGW + 1], a
	inc hl
	ld a, [wLGG + 2]
	and [hl]
	ld [wLGGW + 2], a
	ld hl, wLGG
	call Popcnt3
	ld [wLGGain], a
	ld hl, wLGGW
	call Popcnt3
	ld hl, wLGGain
	add a, [hl]
	add a, 4
	ret

IsStab:
	ld b, a
	ld a, [wLGMStab]
	cp b
	jr z, .y
	ld a, [wLGMStab + 1]
	cp b
	jr z, .y
	ld a, [wLGMStab + 2]
	cp b
	jr z, .y
	and a
	ret
.y
	scf
	ret

; a = move index -> carry if already chosen
IsChosen:
	ld c, a
	ld a, [wLGNch]
	and a
	ret z
	ld b, a
	ld hl, wLGChosen
.l
	ld a, [hl+]
	cp c
	jr z, .y
	dec b
	jr nz, .l
	and a
	ret
.y
	scf
	ret

; a = damaging move index: append, mark its type used and its super-effective types covered
Take:
	push af
	call AppendChosen
	pop af
	ld c, 2
	call MvField
	ld [wLGT2], a
	ld hl, wLGUsedT
	call SetBit24
	ld a, [wLGT2]
	call SeRec
	ld de, wLGCov
	ld b, 3
.l
	ld a, [de]
	or [hl]
	ld [de], a
	inc hl
	inc de
	dec b
	jr nz, .l
	ret

AppendChosen:
	ld c, a
	ld a, [wLGNch]
	ld e, a
	inc a
	ld [wLGNch], a
	ld d, 0
	ld hl, wLGChosen
	add hl, de
	ld [hl], c
	ret

; ───────────────────────────── item (Gen 2) ─────────────────────────────
ChooseItem:
	ld a, 1
	ld [wLGAllAtk], a
	xor a
	ld [wLGI], a
.aa
	ld a, [wLGI]
	ld b, a
	ld a, [wLGNch]
	cp b
	jr z, .aad
	ld e, b
	ld d, 0
	ld hl, wLGChosen
	add hl, de
	ld a, [hl]
	ld c, 3
	call MvField
	cp 2
	jr nz, .aan
	xor a
	ld [wLGAllAtk], a
.aan
	ld hl, wLGI
	inc [hl]
	jr .aa
.aad
	ld a, 4
	call ReqByte
	and 2
	ld a, 2
	jr z, .l2
	dec a
.l2
	ld [wLGLim], a
	ldhl_w wLGItems
	ld a, [hl+]
	ld [wLGNh], a
	ld a, [hl+]
	ld [wLGNtl], a
	ld a, [hl]
	ld [wLGAv], a
	xor a
	ld [wLGAvId], a
	ld a, [wLGAv]
	cp $FF
	jr z, .noav
	call ItemAt
	ld [wLGAvId], a
.noav
	xor a
	ld [wLGNo], a
	ld [wLGI], a
.h
	ld a, [wLGI]
	ld b, a
	ld a, [wLGNh]
	cp b
	jr z, .hd
	ld a, b
	call ItemAt
	ld c, 1
	call Consider
	ld hl, wLGI
	inc [hl]
	jr .h
.hd
	xor a
	ld [wLGI], a
.ty
	ld a, [wLGI]
	cp 3
	jr z, .tyd
	ld e, a
	ld d, 0
	ld hl, wLGMStab
	add hl, de
	ld a, [hl]
	cp $FF
	jr z, .tyn
	ld [wLGCurT], a
	call HasDmgOfType
	jr nc, .tyn
	xor a
	call TypeItemAt
	ld c, 0
	call Consider
	ld a, 1
	call TypeItemAt
	ld c, 0
	call Consider
.tyn
	ld hl, wLGI
	inc [hl]
	jr .ty
.tyd
	xor a
	ld [wLGI], a
.t
	ld a, [wLGI]
	ld b, a
	ld a, [wLGNtl]
	cp b
	jr z, .td
	ld a, [wLGNh]
	add a, b
	call ItemAt
	ld c, 1
	call Consider
	ld hl, wLGI
	inc [hl]
	jr .t
.td
	ld a, [wLGNo]
	and a
	ret z
	cp 4
	jr c, .p
	ld a, 4
.p
	call RandBelow
	ld e, a
	ld d, 0
	ld hl, wLGOpts
	add hl, de
	ld a, [hl]
	ld c, a
	ldhl_w wLGOutPtr
	ld de, 14
	add hl, de
	ld [hl], c
	ld a, [wLGNtitems]
	cp 6
	ret nc
	ld e, a
	inc a
	ld [wLGNtitems], a
	ld d, 0
	ld hl, wLGTitems
	add hl, de
	ld [hl], c
	ret

; a = item id (low byte; Gen 2 ids are < 256), c = 1 to apply the Assault Vest rule
Consider:
	and a
	ret z
	ld [wLGCid], a
	ld a, c
	and a
	jr z, .noav
	ld a, [wLGAllAtk]
	and a
	jr nz, .noav
	ld a, [wLGAvId]
	ld b, a
	ld a, [wLGCid]
	cp b
	ret z
.noav
	ld a, [wLGNo]
	cp 24
	ret nc
	and a
	jr z, .o2
	ld b, a
	ld hl, wLGOpts
	ld a, [wLGCid]
	ld c, a
.o1
	ld a, [hl+]
	cp c
	ret z
	dec b
	jr nz, .o1
.o2
	ld a, [wLGNtitems]
	and a
	jr z, .o4
	ld b, a
	ld e, 0
	ld hl, wLGTitems
	ld a, [wLGCid]
	ld c, a
.o3
	ld a, [hl+]
	cp c
	jr nz, .o3n
	inc e
.o3n
	dec b
	jr nz, .o3
	ld a, [wLGLim]
	dec a
	cp e
	ret c
.o4
	ld a, 7
	call ReqByte
	cp 7
	jr c, .o5
	ld a, 6
.o5
	and a
	jr z, .add
	ld b, a
	ldhl_w wLGReq
	ld de, 24
	add hl, de
	ld a, [wLGCid]
	ld c, a
.o6
	ld a, [hl+]
	cp c
	jr nz, .o6n
	ld a, [hl]
	and a
	ret z
.o6n
	inc hl
	dec b
	jr nz, .o6
.add
	ld a, [wLGNo]
	ld e, a
	inc a
	ld [wLGNo], a
	ld d, 0
	ld hl, wLGOpts
	add hl, de
	ld a, [wLGCid]
	ld [hl], a
	ret

HasDmgOfType:
	xor a
	ld [wLGI2], a
.l
	ld a, [wLGI2]
	ld b, a
	ld a, [wLGNch]
	cp b
	jr z, .no
	ld e, b
	ld d, 0
	ld hl, wLGChosen
	add hl, de
	ld a, [hl]
	ld [wLGTmpIdx], a
	ld c, 3
	call MvField
	cp 2
	jr z, .n
	ld a, [wLGTmpIdx]
	ld c, 2
	call MvField
	ld b, a
	ld a, [wLGCurT]
	cp b
	jr z, .y
.n
	ld hl, wLGI2
	inc [hl]
	jr .l
.no
	and a
	ret
.y
	scf
	ret

ItemAt:
	ld e, a
	ld d, 0
	ldhl_w wLGItems
	add hl, de
	add hl, de
	ld de, 4
	add hl, de
	ld a, [hl]
	ret

TypeItemAt:
	add a, a
	ld c, a
	ld a, [wLGNh]
	ld b, a
	ld a, [wLGNtl]
	add a, b
	ld e, a
	ld d, 0
	ldhl_w wLGItems
	add hl, de
	add hl, de
	ld a, [wLGCurT]
	add a, a
	add a, a
	add a, c
	add a, 4
	ld e, a
	ld d, 0
	add hl, de
	ld a, [hl]
	ret

; ───────────────────────────── Gen 1 disguise stats ─────────────────────────────
; pokered CalcStat with DV 15 and Stat Exp 65535: ((base + 15) * 2 + 63) * level / 100 + (level + 10 | 5), cap 999
DisguiseStats:
	ld a, 5
	call ReqByte
	and a
	jr nz, .lv
	ld a, 100
.lv
	ld [wLGLv], a
	xor a
	ld [wLGStatI], a
.l
	ld a, [wLGStatI]
	cp 5
	ret z
	ld e, a
	ld d, 0
	ld hl, StatFields
	add hl, de
	ld c, [hl]
	ld a, [wLGMSp]
	call SpField
	ld l, a
	ld h, 0
	ld de, 15
	add hl, de
	add hl, hl
	ld de, 63
	add hl, de
	ld d, h
	ld e, l
	ld a, [wLGLv]
	ld c, a
	call Mul16x8
	ld a, l
	ld [wLGX], a
	ld a, h
	ld [wLGX + 1], a
	ld a, b
	ld [wLGX + 2], a
	xor a
	ld [wLGDiv], a
	ld a, $20
	ld [wLGDiv + 1], a
	ld a, $03
	ld [wLGDiv + 2], a
	ld de, 0
	ld b, 12
.dv
	sla e
	rl d
	ld a, [wLGX]
	ld hl, wLGDiv
	sub [hl]
	ld [wLGTmp], a
	ld a, [wLGX + 1]
	inc hl
	sbc [hl]
	ld [wLGTmp + 1], a
	ld a, [wLGX + 2]
	inc hl
	sbc [hl]
	jr c, .ns
	ld [wLGX + 2], a
	ld a, [wLGTmp + 1]
	ld [wLGX + 1], a
	ld a, [wLGTmp]
	ld [wLGX], a
	inc e
.ns
	ld hl, wLGDiv + 2
	srl [hl]
	dec hl
	rr [hl]
	dec hl
	rr [hl]
	dec b
	jr nz, .dv
	ld h, d
	ld l, e
	ld a, [wLGStatI]
	and a
	jr nz, .five
	ld a, [wLGLv]
	ld e, a
	ld d, 0
	add hl, de
	ld de, 10
	add hl, de
	jr .cap
.five
	ld de, 5
	add hl, de
.cap
	ld a, h
	cp $03
	jr c, .w
	jr nz, .c999
	ld a, l
	cp $E8
	jr c, .w
.c999
	ld hl, 999
.w
	ld b, h
	ld c, l
	ld a, [wLGStatI]
	add a, a
	add a, 28
	ld e, a
	ld d, 0
	ldhl_w wLGOutPtr
	add hl, de
	ld [hl], c
	inc hl
	ld [hl], b
	ld hl, wLGStatI
	inc [hl]
	jp .l

; ───────────────────────────── helpers ─────────────────────────────
; xorshift32 on wLGSeed: x ^= x << 13; x ^= x >> 17; x ^= x << 5
Next32:
	ld hl, wLGSeed
	ld a, [hl+]
	ld [wLGTmp + 1], a
	ld a, [hl+]
	ld [wLGTmp + 2], a
	ld a, [hl]
	ld [wLGTmp + 3], a
	xor a
	ld [wLGTmp], a
	ld b, 5
	call ShlTmp
	call XorTmp
	ld a, [wLGSeed + 2]
	ld [wLGTmp], a
	ld a, [wLGSeed + 3]
	ld [wLGTmp + 1], a
	xor a
	ld [wLGTmp + 2], a
	ld [wLGTmp + 3], a
	ld hl, wLGTmp + 1
	srl [hl]
	dec hl
	rr [hl]
	call XorTmp
	ld hl, wLGSeed
	ld de, wLGTmp
	ld b, 4
.cp
	ld a, [hl+]
	ld [de], a
	inc de
	dec b
	jr nz, .cp
	ld b, 5
	call ShlTmp
	jp XorTmp

ShlTmp:
	ld hl, wLGTmp
	sla [hl]
	inc hl
	rl [hl]
	inc hl
	rl [hl]
	inc hl
	rl [hl]
	dec b
	jr nz, ShlTmp
	ret

XorTmp:
	ld hl, wLGSeed
	ld de, wLGTmp
	ld b, 4
.l
	ld a, [de]
	xor [hl]
	ld [hl+], a
	inc de
	dec b
	jr nz, .l
	ret

; a = n -> a = (high word of the next xorshift32 output * n) >> 16
RandBelow:
	push af
	call Next32
	pop af
	ld c, a
	ld a, [wLGSeed + 2]
	ld e, a
	ld a, [wLGSeed + 3]
	ld d, a
	call Mul16x8
	ld a, b
	ret

; de * c -> b:h:l (24-bit). Clobbers a, c.
Mul16x8:
	ld hl, 0
	ld b, 0
	ld a, 8
.l
	add hl, hl
	rl b
	sla c
	jr nc, .s
	add hl, de
	jr nc, .s
	inc b
.s
	dec a
	jr nz, .l
	ret

; a = move index i, wLGKey = member key -> a = jitter 0..40
Jitter:
	ld c, a
	ld a, [wLGKey]
	xor c
	ld l, a
	ld a, [wLGKey + 1]
	ld h, a
	ld a, l
	rrca
	and $80
	ld e, a
	ld a, h
	rrca
	and $80
	ld d, a
	ld a, l
	srl a
	or d
	xor h
	ld h, a
	ld a, e
	xor l
	ld l, a
	ld a, h
	srl a
	xor l
	ld l, a
	ld a, h
	xor l
	ld h, a
	xor l
	ld e, a
	ld d, 0
	ld c, 41
	call Mul16x8
	ld a, h
	ret

; a = bit number, hl = 3-byte mask
SetBit24:
	cp 8
	jr c, .s
	sub 8
	inc hl
	jr SetBit24
.s
	ld b, a
	inc b
	ld a, 1
.sh
	dec b
	jr z, .d
	add a, a
	jr .sh
.d
	or [hl]
	ld [hl], a
	ret

; a = bit number, hl = 3-byte mask -> nz if set
TestBit24:
	cp 8
	jr c, .s
	sub 8
	inc hl
	jr TestBit24
.s
	ld b, a
	inc b
	ld a, [hl]
.sh
	dec b
	jr z, .d
	rrca
	jr .sh
.d
	and 1
	ret

; hl = 3 bytes -> a = number of set bits
Popcnt3:
	ld c, 0
	ld d, 3
.byte
	ld a, [hl+]
	ld b, 8
.bit
	rrca
	jr nc, .z
	inc c
.z
	dec b
	jr nz, .bit
	dec d
	jr nz, .byte
	ld a, c
	ret

; a = header offset -> hl = table base + word at that offset
TabPtr:
	ld e, a
	ld d, 0
	ldhl_w wLGTab
	push hl
	add hl, de
	ld a, [hl+]
	ld e, a
	ld d, [hl]
	pop hl
	add hl, de
	ret

; a = request offset -> a = request byte
ReqByte:
	ld e, a
	ld d, 0
	ldhl_w wLGReq
	add hl, de
	ld a, [hl]
	ret

; a = game type id -> a = type index, $FF stays $FF (mixed / none), $FE when unknown
TypeIndex:
	cp $FF
	ret z
	ld c, a
	ldhl_w wLGTid
	ld a, [wLGNt]
	ld b, a
	ld e, 0
.l
	ld a, [hl+]
	cp c
	jr z, .f
	inc e
	dec b
	jr nz, .l
	ld a, $FE
	ret
.f
	ld a, e
	ret

; a = type index -> a = game type id (keeps bc)
TypeId:
	push bc
	ld e, a
	ld d, 0
	ldhl_w wLGTid
	add hl, de
	ld a, [hl]
	pop bc
	ret

; a = species index -> hl = species record (28 bytes each)
SpRec:
	ld l, a
	ld h, 0
	add hl, hl
	add hl, hl
	ld d, h
	ld e, l
	add hl, hl
	add hl, hl
	add hl, hl
	ld a, l
	sub e
	ld l, a
	ld a, h
	sbc d
	ld h, a
	ld a, [wLGSp]
	ld e, a
	ld a, [wLGSp + 1]
	ld d, a
	add hl, de
	ret

; a = species index, c = field -> a
SpField:
	push bc
	call SpRec
	pop bc
	ld b, 0
	add hl, bc
	ld a, [hl]
	ret

; a = move index -> hl = move record (6 bytes each)
MvRec:
	ld l, a
	ld h, 0
	add hl, hl
	ld d, h
	ld e, l
	add hl, hl
	add hl, de
	ld a, [wLGMv]
	ld e, a
	ld a, [wLGMv + 1]
	ld d, a
	add hl, de
	ret

; a = move index, c = field -> a
MvField:
	push bc
	call MvRec
	pop bc
	ld b, 0
	add hl, bc
	ld a, [hl]
	ret

; a = type index -> hl = its super-effective mask (4 bytes; 3 used)
SeRec:
	add a, a
	add a, a
	ld e, a
	ld d, 0
	ldhl_w wLGSe
	add hl, de
	ret
LG_End::

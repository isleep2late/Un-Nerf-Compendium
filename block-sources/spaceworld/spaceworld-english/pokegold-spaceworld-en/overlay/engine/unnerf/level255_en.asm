INCLUDE "constants.asm"

SECTION "UNC Level255 00:0068", ROM0[$0068]
IF DEF(UNC_LEVEL255)
UnNerfLevel255Start::
	db $FA, $1D, $CE, $FE, $03, $28, $08, $FE, $05, $3E, $FF, $C0, $3E, $ED, $C9, $3E, $F5, $C9
UnNerfCalcLevelExp::
	db $CD, $68, $00, $3C, $BA, $C2, $D1, $4C, $3E, $FF, $E0, $B4, $E0, $B5, $E0, $B6, $C9
UnNerfExpCarry::
	db $77, $D0, $2B, $34, $C0, $3E, $FF, $22, $22, $77, $C9
UnNerfMaxLevelExp::
	db $CD, $68, $00, $57, $21, $D1, $4C, $3E, $14, $CD, $A8, $2F, $C9
UnNerfExpBarEntry::
	db $CD, $68, $00, $3D, $B8, $30, $01, $47, $E5, $D5, $50, $D5, $C3, $78, $68
UnNerfLevelVsCapHL::
	db $C5, $CD, $68, $00, $47, $7E, $B8, $C1, $C9
UnNerfTempCapB::
	db $D5, $E5, $FA, $7F, $CD, $EA, $5B, $CB, $CD, $4B, $3A, $CD, $68, $00, $E1, $D1, $47, $FA, $9E, $CD, $B8, $C9
UnNerfTempMonNextLevel::
	db $C5, $CD, $BB, $00, $30, $04, $3C, $EA, $9E, $CD, $C1, $C9
UnNerfTempMonExpToNext::
	db $C5, $CD, $BB, $00, $C1, $D0, $3C, $57, $21, $D1, $4C, $3E, $14, $CD, $A8, $2F, $37, $C9
UnNerfPsywaveLevel::
	db $CB, $3F, $80, $D0, $3E, $FF, $C9
ELSE
	db $C5, $F7, $1B, $BA, $E7, $F5, $6D, $B6, $7B, $FD, $F8, $37, $DD, $17, $F5, $F7, $FF, $F9, $72, $BB, $AF, $F7, $EF, $5C, $12, $00, $BA, $17, $02, $15, $C0, $12, $7E, $03, $10, $08, $00, $41, $00, $48, $2C, $01, $3E, $00, $C0, $50, $01, $00, $82, $43, $00, $03, $06, $B2, $07, $50, $29, $33, $50, $47, $50, $D0, $04, $E1, $05, $31, $84, $50, $2F, $84, $01, $82, $38, $82, $04, $10, $15, $70, $02, $10, $23, $61, $38, $00, $01, $06, $32, $50, $D1, $23, $04, $85, $22, $44, $A9, $01, $B4, $61, $00, $40, $24, $3C, $0C, $06, $0A, $19, $A0, $21, $1A, $15, $30, $11, $02, $14, $00, $12, $07, $47, $00, $41, $D0, $B1, $4A, $4C, $01, $E1, $00, $2C, $00, $00, $02, $93, $29, $4C, $01, $08, $A1, $28, $79, $05, $51, $44
ENDC

SECTION "UNC Level255 0A:4962", ROMX[$4962], BANK[$0A]
IF DEF(UNC_LEVEL255)
	db $00, $00
ELSE
	db $30, $2C
ENDC

SECTION "UNC Level255 0D:4B57", ROMX[$4B57], BANK[$0D]
IF DEF(UNC_LEVEL255)
	db $FF
ELSE
	db $65
ENDC

SECTION "UNC Level255 0D:5ACA", ROMX[$5ACA], BANK[$0D]
IF DEF(UNC_LEVEL255)
	db $CD, $EF, $00
ELSE
	db $CB, $3F, $80
ENDC

SECTION "UNC Level255 0F:64C9", ROMX[$64C9], BANK[$0F]
IF DEF(UNC_LEVEL255)
	db $CD, $8B, $00, $00, $00
ELSE
	db $77, $30, $02, $2B, $34
ENDC

SECTION "UNC Level255 0F:64E0", ROMX[$64E0], BANK[$0F]
IF DEF(UNC_LEVEL255)
	db $CD, $96, $00, $00, $00, $00, $00, $00, $00, $00
ELSE
	db $16, $64, $21, $D1, $4C, $3E, $14, $CD, $A8, $2F
ENDC

SECTION "UNC Level255 0F:6874", ROMX[$6874], BANK[$0F]
IF DEF(UNC_LEVEL255)
	db $C3, $A3, $00, $00
ELSE
	db $E5, $D5, $50, $D5
ENDC

SECTION "UNC Level255 14:4418", ROMX[$4418], BANK[$14]
IF DEF(UNC_LEVEL255)
	db $CD, $D1, $00, $00, $00, $00, $00, $00
ELSE
	db $FE, $64, $28, $04, $3C, $EA, $9E, $CD
ENDC

SECTION "UNC Level255 14:4491", ROMX[$4491], BANK[$14]
IF DEF(UNC_LEVEL255)
	db $CD, $DD, $00, $30, $22, $00, $00, $00, $00, $00, $00, $00
ELSE
	db $FA, $9E, $CD, $FE, $64, $28, $20, $3C, $57, $CD, $D1, $4C
ENDC

SECTION "UNC Level255 14:4CB7", ROMX[$4CB7], BANK[$14]
IF DEF(UNC_LEVEL255)
	db $7A, $00
ELSE
	db $D1, $4C
ENDC


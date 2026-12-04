UnNerfRegenToggles:
	db $d4, $15, $fc
	db $0f, $03, $f7
	db $66, $0e, $fb
	db $c9, $10, $f9
	db $3b, $0d, $ed
	db $d8, $18, $fc
	db $17, $03, $1f
	db $24, $04, $bf
	db $1a, $04, $fe
	db $53, $0b, $fc
	db $ea, $16, $8f
	db $14, $03, $ef
	db $da, $19, $fe
	db $6c, $1a, $cf
	db $68, $0e, $bf
	db $23, $04, $df
	db $c6, $0f, $fd
	db $d8, $17, $bf
	db $93, $07, $bf
	db $67, $0e, $ef
	db $9b, $08, $7f
	db $3d, $0d, $1f
	db $91, $07, $ef
	db $53, $0a, $00
	db $ca, $10, $af
	db $0d, $03, $fb
	db $d3, $14, $fd
	db $da, $18, $7f
	db $d2, $13, $ef
	db $d7, $17, $df
	db $a5, $09, $fd
	db $d9, $18, $df
	db $d6, $17, $f7
	db $2d, $06, $fb
	db $03, $00, $bf
	db $84, $08, $df
	db $b1, $09, $f3
	db $34, $06, $ef
	db $1b, $04, $fd
	db $c2, $0b, $f7
	db $e3, $1a, $fd
	db $a2, $1c, $f7
	db $53, $09, $1f
	db $ae, $1c, $ef
	db $68, $1c, $df
	db $ff
UnNerfRegenEvents:
	db $36, $0e, $bf
	db $41, $17, $bf
	db $5c, $2c, $bf
	db $86, $35, $fe
	db $9d, $4b, $fe
	db $b2, $6c, $fe
	db $a6, $53, $fe
	db $2d, $0a, $fe
	db $01, $05, $fd
	db $06, $30, $fe
	db $7c, $31, $7f
	db $7e, $31, $8f
	db $b0, $68, $fe
	db $b7, $76, $fe
	db $c3, $90, $fe
	db $a9, $5a, $7f
	db $cf, $df, $7f
	db $21, $a4, $7d
	db $eb, $f1, $df
	db $b1, $6a, $3f
	db $3d, $af, $3f
	db $34, $0d, $fd
	db $44, $7f, $7f
	db $17, $91, $3f
	db $1b, $99, $fc
	db $53, $8d, $fc
	db $c2, $a7, $bf
	db $53, $8c, $01
	db $5e, $bc, $7f
	db $ff
UnNerfRegenEventsHigh:
	db $e3, $18, $fd
	db $a2, $3b, $fb
	db $ff
UnNerfRegenHidden:
	db $18, $01, $bf
	db $e4, $02, $df
	db $d8, $01, $7f
	db $1c, $04, $bf
	db $03, $06, $ef
	db $ff
UnNerfBallList:
	db $71, 2, $e4
	db $68, 12, $e5
	db $ff
UnNerfBallSprites:
	db $71, 1, 9
	dw wSpriteStateData1 + $20
	db BALL_PICTURE
	dw wSpriteStateData2 + $24
	db 6
	dw wSpriteStateData2 + $25
	db 24
	dw wSpriteStateData2 + $26
	db BALL_MOVE1
	dw wMapSpriteData + 2
	db BALL_MOVE2
	dw wMapSpriteData + 3
	db 2
	dw wMapSpriteExtraData + 2
	db $28
	dw wMapSpriteExtraData + 3
	db 0
	dw wNumSprites
	db 2
	db $68, 11, 9
	dw wSpriteStateData1 + $c0
	db BALL_PICTURE
	dw wSpriteStateData2 + $c4
	db 15
	dw wSpriteStateData2 + $c5
	db 26
	dw wSpriteStateData2 + $c6
	db BALL_MOVE1
	dw wMapSpriteData + 22
	db BALL_MOVE2
	dw wMapSpriteData + 23
	db 9
	dw wMapSpriteExtraData + 22
	db $4f
	dw wMapSpriteExtraData + 23
	db 0
	dw wNumSprites
	db 12
	db $ff
UnNerfBallTexts:
	db $71, 2
	dw wMapTextPtr
	db LOW(UnNerfLanceTextPointers)
	dw wMapTextPtr + 1
	db HIGH(UnNerfLanceTextPointers)
	db $ff

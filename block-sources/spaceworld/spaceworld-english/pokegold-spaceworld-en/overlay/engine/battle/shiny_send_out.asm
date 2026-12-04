INCLUDE "constants.asm"

SECTION "engine/battle/shiny_send_out.asm@Enemy send out", ROMX
	call SetSendOutAnimParam
	jr @ + 22

SECTION "engine/battle/shiny_send_out.asm@Player send out", ROMX
	call SetSendOutAnimParam
	jr @ + 22

SECTION "engine/battle/shiny_send_out.asm@SetSendOutAnimParam", ROMX

SetSendOutAnimParam::
	ld a, [wMonDexIndex]
	ld b, 1
	cp DEX_SUNNY
	jr z, .done
	cp DEX_PIKACHU
	jr z, .done
	ld b, 2
	cp DEX_HOHO
	jr z, .done
	ld b, 0
	ld hl, wcddf
	ldh a, [hBattleTurn]
	and a
	jr nz, .check
	ld hl, wca08
.check
	ld a, [hl]
	cp $a0
	jr c, .done
	ld a, [hli]
	and $0f
	cp $0a
	jr c, .done
	ld a, [hl]
	cp $a0
	jr c, .done
	ld a, [hl]
	and $0f
	cp $0a
	jr c, .done
	inc b
.done
	ld a, b
	ld [wca5c], a
	ret

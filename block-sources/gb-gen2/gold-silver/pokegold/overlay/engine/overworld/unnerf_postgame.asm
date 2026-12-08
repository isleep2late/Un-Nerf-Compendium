UnNerfPostgameMapEntry::
	ld de, EVENT_BEAT_ELITE_FOUR
	ld b, CHECK_FLAG
	call EventFlagAction
	ld a, c
	and a
	ret z
	ld hl, UnNerfRegenTable
.loop
	ld a, [hli]
	cp -1
	jr z, .roamers
	ld b, a
	ld a, [hli]
	ld c, a
	ld a, [hli]
	ld e, a
	ld a, [hli]
	ld d, a
	ld a, [wMapGroup]
	cp b
	jr nz, .loop
	ld a, [wMapNumber]
	cp c
	jr nz, .loop
	push hl
	ld b, RESET_FLAG
	call EventFlagAction
	pop hl
	jr .loop

.roamers
	ld de, EVENT_RELEASED_THE_BEASTS
	ld b, CHECK_FLAG
	call EventFlagAction
	ld a, c
	and a
	ret z
	ld hl, wRoamMon1Species
	ld de, UnNerfRoamerTable
.roam_loop
	ld a, [de]
	and a
	ret z
	ld a, [hl]
	and a
	jr nz, .roam_skip
	ld a, [de]
	ld [hli], a
	inc de
	ld a, [de]
	ld [hli], a
	inc de
	ld a, [de]
	ld [hli], a
	inc de
	ld a, [de]
	ld [hli], a
	inc de
	xor a
	ld [hli], a
	ld [hli], a
	ld [hli], a
	jr .roam_loop

.roam_skip
	ld bc, wRoamMon2 - wRoamMon1
	add hl, bc
	inc de
	inc de
	inc de
	inc de
	jr .roam_loop

INCLUDE "data/events/unnerf_roamers.asm"

INCLUDE "data/events/unnerf_regen_table.asm"

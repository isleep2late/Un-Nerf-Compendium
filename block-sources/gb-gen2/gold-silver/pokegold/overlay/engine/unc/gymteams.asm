IF DEF(UNC_GYMTEAMS)
SECTION "UNC Gym Teams", ROMX, BANK[$75]

UNCGym_FillBuffer:
	ld a, [wLinkMode]
	and a
	ret nz
IF !DEF(_GOLD) && !DEF(_SILVER)
	ld a, [wInBattleTowerBattle]
	and 1 << IN_BATTLE_TOWER_BATTLE_F
	ret nz
ENDC
	ld a, [wOtherTrainerClass]
	ld b, a
	ld a, [wOtherTrainerID]
	ld c, a
	ld hl, UNCGymTeams
.find
	ld a, [hli]
	and a
	ret z
	cp b
	jr nz, .skip
	ld a, [hl]
	cp c
	jr z, .found
.skip
	inc hl
	inc hl
	inc hl
	jr .find
.found
	inc hl
	ld a, [hli]
	ld h, [hl]
	ld l, a
IF DEF(UNC_LEVEL255)
	ld a, 255
ELSE
	ld a, 100
ENDC
	ld [wUNCRematchLevel], a
	ld de, wUNCRematchBuffer
	ld b, PARTY_LENGTH
.mon
	ld a, [wUNCRematchLevel]
	cp 255
	jr c, .lv
	dec a
.lv
	ld [de], a
	inc de
	ld c, UNC_RM_MON_BYTES
.byte
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .byte
	dec b
	jr nz, .mon
	ld a, -1
	ld [de], a
	scf
	ret

INCLUDE "data/unc/gymteams.asm"
ENDC

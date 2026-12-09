IF DEF(UNC_GYMTEAMS)
SECTION "UNC Gym Teams", ROMX[$6800], BANK[UNC_RM_BANK]

UncGymTeamParty:
	ld a, [wCurOpponent]
	ld b, a
	ld hl, UncGymTeams
.find
	ld a, [hli]
	and a
	ret z
	cp b
	jr nz, .next
	ld a, [hl]
	and a
	jr z, .found
	ld c, a
	ld a, [wTrainerNo]
	cp c
	jr z, .found
.next
	inc hl
	inc hl
	inc hl
	jr .find
.found
	inc hl
	ld a, [hli]
	ld h, [hl]
	ld l, a
	push hl
	call UncRematchHasLevel255
	ld a, 100
	jr nc, .level
	ld a, 255
.level
	ld [wCurEnemyLevel], a
	ld hl, wEnemyPartyCount
	xor a
	ld [hli], a
	dec a
	ld [hl], a
	pop hl
	ld b, 6
.mon
	push bc
	push hl
	ld a, [hl]
	ld [wCurPartySpecies], a
	ld a, ENEMY_PARTY_DATA
	ld [wMonDataLocation], a
	call AddPartyMon
	pop hl
	push hl
	call UncRematchFixPartyMon
	pop hl
	ld bc, UNC_RM_MON_SIZE
	add hl, bc
	pop bc
	dec b
	jr nz, .mon
	scf
	ret

INCLUDE "data/unc_gymteams.inc"
ENDC

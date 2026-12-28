UnNerfMonHeaderDone::
	ld a, [wd0b5]
	ld [wMonHIndex], a
	ld b, BANK(UnNerfHeaderGuardEN)
	ld hl, UnNerfHeaderGuardEN
	jp Bankswitch

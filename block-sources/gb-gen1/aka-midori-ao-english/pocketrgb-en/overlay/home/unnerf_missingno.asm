UnNerfMonHeaderDone::
	ld a, [wd0b5]
	ld [wMonHIndex], a
	ld b, BANK(UnNerfMissingNoHeaderFix)
	ld hl, UnNerfMissingNoHeaderFix
	jp Bankswitch

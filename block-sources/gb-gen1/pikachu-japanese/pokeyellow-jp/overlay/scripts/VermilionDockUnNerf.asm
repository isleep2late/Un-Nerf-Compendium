UnNerfDock_Script:
	ld hl, UnNerfMapScriptBody
	jr UnNerfDockFar

VermilionDockTruckText:
	text_asm
	ld hl, UnNerfTruckBody
	jr UnNerfDockFar

UnNerfOakEntry:
	ld hl, UnNerfOakBody
UnNerfDockFar:
	ld b, BANK(UnNerfDockBody)
	call Bankswitch
	jp hl

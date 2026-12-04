UnNerfLancesRoom_TextPointers:
	dw LancesRoomLanceText
	dw PickUpItemText

UnNerfLancesRoom_Object:
	db $3

	def_warp_events
	warp_event 24, 16, AGATHAS_ROOM, 3
	warp_event  5,  0, CHAMPIONS_ROOM, 1
	warp_event  6,  0, CHAMPIONS_ROOM, 1

	def_bg_events

	def_object_events
	object_event  6,  1, SPRITE_LANCE, STAY, DOWN, TEXT_LANCESROOM_LANCE, OPP_LANCE, 1
	object_event 19,  1, SPRITE_POKE_BALL, STAY, NONE, TEXT_LANCESROOM_LANCE + 1, RARE_CANDY

	def_warps_to LANCES_ROOM

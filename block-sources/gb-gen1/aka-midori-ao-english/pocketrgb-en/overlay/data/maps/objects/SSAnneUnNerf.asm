SSAnneB1F_Object:
	db $c

	def_warps
	warp 23,  3, 8, SS_ANNE_B1F_ROOMS
	warp 19,  3, 6, SS_ANNE_B1F_ROOMS
	warp 15,  3, 4, SS_ANNE_B1F_ROOMS
	warp 11,  3, 2, SS_ANNE_B1F_ROOMS
	warp  7,  3, 0, SS_ANNE_B1F_ROOMS
	warp 27,  5, 9, SS_ANNE_1F
	warp 27,  3, 10, SS_ANNE_B1F_ROOMS

	def_signs

	def_objects

	def_warps_to SS_ANNE_B1F
SSAnneB1FRooms_Object:
	db $c

	def_warps
	warp  2,  5, 4, SS_ANNE_B1F
	warp  3,  5, 4, SS_ANNE_B1F
	warp 12,  5, 3, SS_ANNE_B1F
	warp 13,  5, 3, SS_ANNE_B1F
	warp 22,  5, 2, SS_ANNE_B1F
	warp 23,  5, 2, SS_ANNE_B1F
	warp  2, 15, 1, SS_ANNE_B1F
	warp  3, 15, 1, SS_ANNE_B1F
	warp 12, 15, 0, SS_ANNE_B1F
	warp 13, 15, 0, SS_ANNE_B1F
	warp 22, 15, 6, SS_ANNE_B1F
	warp 23, 15, 6, SS_ANNE_B1F

	def_signs

	def_objects
	object SPRITE_SAILOR, 0, 13, STAY, DOWN, 1, OPP_SAILOR, 3
	object SPRITE_SAILOR, 2, 11, STAY, DOWN, 2, OPP_SAILOR, 4
	object SPRITE_SAILOR, 12, 3, STAY, LEFT, 3, OPP_SAILOR, 5
	object SPRITE_SAILOR, 22, 2, STAY, DOWN, 4, OPP_SAILOR, 6
	object SPRITE_SAILOR, 0, 2, STAY, RIGHT, 5, OPP_SAILOR, 7
	object SPRITE_FISHER, 0, 4, STAY, RIGHT, 6, OPP_FISHER, 2
	object SPRITE_SUPER_NERD, 10, 13, STAY, RIGHT, 7
	object SPRITE_MONSTER, 11, 12, STAY, NONE, 8
	object SPRITE_POKE_BALL, 20, 2, STAY, NONE, 9, ETHER
	object SPRITE_POKE_BALL, 10, 2, STAY, NONE, 10, TM_REST
	object SPRITE_POKE_BALL, 12, 11, STAY, NONE, 11, MAX_POTION

	def_warps_to SS_ANNE_B1F_ROOMS

IF DEF(_RED)
UncGymTeams:
	db OPP_BROCK, 1
	dw UncGymTeams_brock
	db OPP_MISTY, 1
	dw UncGymTeams_misty
	db OPP_LT_SURGE, 1
	dw UncGymTeams_lt_surge
	db OPP_ERIKA, 1
	dw UncGymTeams_erika
	db OPP_KOGA, 1
	dw UncGymTeams_koga
	db OPP_SABRINA, 1
	dw UncGymTeams_sabrina
	db OPP_BLAINE, 1
	dw UncGymTeams_blaine
	db OPP_GIOVANNI, 3
	dw UncGymTeams_giovanni
	db OPP_LORELEI, 1
	dw UncGymTeams_lorelei
	db OPP_BRUNO, 1
	dw UncGymTeams_bruno
	db OPP_AGATHA, 1
	dw UncGymTeams_agatha
	db OPP_LANCE, 1
	dw UncGymTeams_lance
	db OPP_RIVAL3, 0
	dw UncGymTeams_champion
	db 0
UncGymTeams_brock:
	db $ab, $05, $02, $9d, $41, $59, $19, $00 ; Aerodactyl
	db $31, $05, $04, $9d, $59, $41, $26, $00 ; Golem
	db $63, $05, $15, $9d, $39, $3b, $5e, $00 ; Omastar
	db $5b, $05, $15, $9d, $39, $59, $41, $00 ; Kabutops
	db $22, $05, $04, $9d, $59, $3b, $41, $00 ; Onix
	db $01, $04, $05, $59, $9d, $41, $22, $00 ; Rhydon
UncGymTeams_misty:
	db $16, $15, $02, $39, $41, $59, $3b, $00 ; Gyarados
	db $8a, $15, $15, $39, $59, $41, $9d, $00 ; Kingler
	db $8b, $15, $19, $38, $3b, $59, $7e, $00 ; Cloyster
	db $63, $05, $15, $9d, $38, $3b, $5e, $00 ; Omastar
	db $08, $15, $18, $38, $5e, $7e, $3b, $00 ; Slowbro
	db $5b, $05, $15, $9d, $39, $59, $41, $00 ; Kabutops
UncGymTeams_lt_surge:
	db $68, $17, $17, $55, $7e, $39, $3b, $00 ; Jolteon
	db $4b, $17, $02, $55, $41, $39, $7e, $00 ; Zapdos
	db $8d, $17, $17, $55, $3b, $39, $7e, $00 ; Electrode
	db $55, $17, $17, $55, $59, $3b, $7e, $00 ; Raichu
	db $35, $17, $17, $55, $59, $3b, $7e, $00 ; Electabuzz
	db $36, $17, $17, $55, $3b, $7e, $39, $00 ; Magneton
UncGymTeams_erika:
	db $2e, $07, $16, $29, $4b, $9d, $59, $00 ; Parasect
	db $1e, $16, $16, $4b, $3b, $7e, $5e, $00 ; Tangela
	db $be, $16, $03, $4b, $7c, $59, $3b, $00 ; Victreebel
	db $9a, $16, $03, $4b, $7c, $3b, $59, $00 ; Venusaur
	db $0a, $16, $18, $4b, $5e, $3b, $7e, $00 ; Exeggutor
	db $bb, $16, $03, $4b, $7c, $3b, $59, $00 ; Vileplume
UncGymTeams_koga:
	db $07, $03, $04, $7c, $59, $3b, $7e, $00 ; Nidoking
	db $10, $03, $04, $7c, $59, $3b, $7e, $00 ; Nidoqueen
	db $be, $16, $03, $4b, $7c, $59, $3b, $00 ; Victreebel
	db $8f, $03, $03, $7c, $59, $3b, $7e, $00 ; Weezing
	db $72, $07, $03, $29, $7c, $59, $41, $00 ; Beedrill
	db $2d, $03, $03, $7c, $59, $3b, $41, $00 ; Arbok
UncGymTeams_sabrina:
	db $15, $18, $18, $5e, $3b, $59, $7e, $00 ; Mew
	db $48, $19, $18, $3b, $5e, $7e, $39, $00 ; Jynx
	db $98, $15, $18, $38, $5e, $3b, $7e, $00 ; Starmie
	db $2a, $18, $18, $5e, $3b, $7e, $39, $00 ; Mr. Mime
	db $08, $15, $18, $39, $5e, $7e, $3b, $00 ; Slowbro
	db $81, $18, $18, $5e, $3b, $7e, $39, $00 ; Hypno
UncGymTeams_blaine:
	db $33, $14, $14, $7e, $59, $3b, $5e, $00 ; Magmar
	db $b4, $14, $02, $7e, $41, $3b, $59, $00 ; Charizard
	db $a4, $14, $14, $35, $59, $3b, $55, $00 ; Rapidash
	db $67, $14, $14, $7e, $59, $3b, $41, $00 ; Flareon
	db $49, $14, $02, $35, $41, $3b, $59, $00 ; Moltres
	db $14, $14, $14, $35, $59, $3b, $41, $00 ; Arcanine
UncGymTeams_giovanni:
	db $31, $05, $04, $9d, $59, $41, $26, $00 ; Golem
	db $01, $04, $05, $59, $9d, $41, $26, $00 ; Rhydon
	db $07, $03, $04, $7c, $59, $3b, $41, $00 ; Nidoking
	db $91, $04, $04, $59, $3b, $41, $88, $00 ; Marowak
	db $22, $05, $04, $9d, $59, $3b, $41, $00 ; Onix
	db $61, $04, $04, $59, $41, $3b, $88, $00 ; Sandslash
UncGymTeams_lorelei:
	db $4a, $19, $02, $3b, $41, $39, $7e, $00 ; Articuno
	db $8b, $15, $19, $38, $3b, $7e, $59, $00 ; Cloyster
	db $48, $19, $18, $3b, $5e, $38, $35, $00 ; Jynx
	db $78, $15, $19, $39, $3b, $7e, $5e, $00 ; Dewgong
	db $13, $15, $19, $38, $3b, $7e, $5e, $00 ; Lapras
	db $83, $18, $18, $3b, $38, $7e, $5e, $00 ; Omastar
UncGymTeams_bruno:
	db $2c, $01, $01, $88, $59, $41, $22, $00 ; Hitmonchan
	db $2b, $01, $01, $88, $59, $41, $9d, $00 ; Hitmonlee
	db $6f, $15, $01, $38, $88, $3b, $59, $00 ; Poliwrath
	db $75, $01, $01, $88, $59, $41, $3b, $00 ; Primeape
	db $7e, $01, $01, $88, $59, $41, $3b, $00 ; Machamp
	db $83, $18, $18, $88, $9d, $3b, $5e, $00 ; Onix
UncGymTeams_agatha:
	db $0e, $08, $03, $7a, $7c, $3b, $39, $00 ; Gengar
	db $83, $18, $18, $7a, $7c, $3b, $59, $00 ; Vileplume
	db $15, $18, $18, $7a, $7c, $59, $3b, $00 ; Tentacruel
	db $83, $18, $18, $7a, $7c, $3b, $38, $00 ; Beedrill
	db $15, $18, $18, $7a, $7c, $59, $3b, $00 ; Arbok
	db $83, $18, $18, $7a, $7c, $3b, $39, $00 ; Nidoqueen
UncGymTeams_lance:
	db $42, $1a, $02, $41, $59, $3b, $88, $00 ; Dragonite
	db $83, $18, $18, $41, $3b, $38, $7e, $00 ; Fearow
	db $15, $18, $18, $41, $3b, $59, $7e, $00 ; Scyther
	db $83, $18, $18, $41, $3b, $59, $7e, $00 ; Aerodactyl
	db $15, $18, $18, $41, $59, $3b, $7e, $00 ; Articuno
	db $83, $18, $18, $41, $3b, $59, $55, $00 ; Moltres
UncGymTeams_champion:
	db $0e, $08, $03, $7a, $7c, $3b, $38, $00 ; Gengar
	db $83, $18, $18, $4b, $5e, $7e, $3b, $00 ; Blastoise
	db $15, $18, $18, $7e, $59, $3b, $57, $00 ; Pidgeot
	db $83, $18, $18, $55, $39, $7e, $5e, $00 ; Rhydon
	db $15, $18, $18, $41, $7a, $3b, $59, $00 ; Gyarados
	db $83, $18, $18, $19, $9d, $3b, $5e, $00 ; Arcanine
ELIF DEF(_GREEN)
UncGymTeams:
	db OPP_BROCK, 1
	dw UncGymTeams_brock
	db OPP_MISTY, 1
	dw UncGymTeams_misty
	db OPP_LT_SURGE, 1
	dw UncGymTeams_lt_surge
	db OPP_ERIKA, 1
	dw UncGymTeams_erika
	db OPP_KOGA, 1
	dw UncGymTeams_koga
	db OPP_SABRINA, 1
	dw UncGymTeams_sabrina
	db OPP_BLAINE, 1
	dw UncGymTeams_blaine
	db OPP_GIOVANNI, 3
	dw UncGymTeams_giovanni
	db OPP_LORELEI, 1
	dw UncGymTeams_lorelei
	db OPP_BRUNO, 1
	dw UncGymTeams_bruno
	db OPP_AGATHA, 1
	dw UncGymTeams_agatha
	db OPP_LANCE, 1
	dw UncGymTeams_lance
	db OPP_RIVAL3, 0
	dw UncGymTeams_champion
	db 0
UncGymTeams_brock:
	db $5b, $05, $15, $9d, $38, $59, $41, $00 ; Kabutops
	db $01, $04, $05, $59, $9d, $41, $26, $00 ; Rhydon
	db $63, $05, $15, $9d, $39, $3b, $5e, $00 ; Omastar
	db $ab, $05, $02, $9d, $41, $59, $3b, $00 ; Aerodactyl
	db $22, $05, $04, $9d, $59, $3b, $41, $00 ; Onix
	db $31, $05, $04, $9d, $59, $41, $19, $00 ; Golem
UncGymTeams_misty:
	db $8a, $15, $15, $39, $41, $59, $9d, $00 ; Kingler
	db $5b, $05, $15, $9d, $39, $59, $41, $00 ; Kabutops
	db $13, $15, $19, $39, $3b, $7e, $5e, $00 ; Lapras
	db $6f, $15, $01, $39, $88, $3b, $59, $00 ; Poliwrath
	db $08, $15, $18, $38, $5e, $7e, $3b, $00 ; Slowbro
	db $16, $15, $02, $39, $41, $59, $3b, $00 ; Gyarados
UncGymTeams_lt_surge:
	db $36, $17, $17, $55, $7e, $38, $5e, $00 ; Magneton
	db $8d, $17, $17, $55, $7e, $39, $5e, $00 ; Electrode
	db $35, $17, $17, $55, $59, $3b, $7e, $00 ; Electabuzz
	db $4b, $17, $02, $55, $41, $3b, $59, $00 ; Zapdos
	db $55, $17, $17, $55, $59, $3b, $35, $00 ; Raichu
	db $68, $17, $17, $55, $3b, $38, $7e, $00 ; Jolteon
UncGymTeams_erika:
	db $2e, $07, $16, $29, $4b, $9d, $59, $00 ; Parasect
	db $0a, $16, $18, $4b, $5e, $3b, $7e, $00 ; Exeggutor
	db $1e, $16, $16, $4b, $3b, $7e, $5e, $00 ; Tangela
	db $9a, $16, $03, $4b, $7c, $3b, $59, $00 ; Venusaur
	db $bb, $16, $03, $4b, $7c, $3b, $59, $00 ; Vileplume
	db $be, $16, $03, $4b, $7c, $59, $3b, $00 ; Victreebel
UncGymTeams_koga:
	db $82, $03, $02, $7c, $41, $59, $3b, $00 ; Golbat
	db $2d, $03, $03, $7c, $59, $3b, $7e, $00 ; Arbok
	db $77, $07, $03, $29, $7c, $3b, $38, $00 ; Venomoth
	db $8f, $03, $03, $7c, $59, $3b, $35, $00 ; Weezing
	db $72, $07, $03, $29, $7c, $59, $41, $00 ; Beedrill
	db $88, $03, $03, $7c, $59, $3b, $41, $00 ; Muk
UncGymTeams_sabrina:
	db $95, $18, $18, $5e, $3b, $7e, $39, $00 ; Alakazam
	db $48, $19, $18, $3b, $5e, $7e, $38, $00 ; Jynx
	db $15, $18, $18, $5e, $3b, $59, $7e, $00 ; Mew
	db $98, $15, $18, $39, $5e, $3b, $7e, $00 ; Starmie
	db $08, $15, $18, $38, $5e, $3b, $7e, $00 ; Slowbro
	db $83, $18, $18, $5e, $3b, $7e, $39, $00 ; Mewtwo
UncGymTeams_blaine:
	db $33, $14, $14, $7e, $59, $3b, $55, $00 ; Magmar
	db $14, $14, $14, $35, $59, $3b, $41, $00 ; Arcanine
	db $a4, $14, $14, $7e, $59, $3b, $55, $00 ; Rapidash
	db $b4, $14, $02, $7e, $41, $59, $3b, $00 ; Charizard
	db $53, $14, $14, $7e, $3b, $59, $55, $00 ; Ninetales
	db $49, $14, $02, $7e, $41, $3b, $59, $00 ; Moltres
UncGymTeams_giovanni:
	db $76, $04, $04, $59, $3b, $7e, $55, $00 ; Dugtrio
	db $91, $04, $04, $59, $41, $3b, $88, $00 ; Marowak
	db $01, $04, $05, $59, $9d, $41, $19, $00 ; Rhydon
	db $07, $03, $04, $7c, $59, $3b, $41, $00 ; Nidoking
	db $22, $05, $04, $9d, $59, $3b, $41, $00 ; Onix
	db $31, $05, $04, $9d, $59, $41, $22, $00 ; Golem
UncGymTeams_lorelei:
	db $48, $19, $18, $3b, $5e, $7e, $38, $00 ; Jynx
	db $78, $15, $19, $38, $3b, $7e, $5e, $00 ; Dewgong
	db $8b, $15, $19, $39, $3b, $59, $35, $00 ; Cloyster
	db $13, $15, $19, $39, $3b, $7e, $5e, $00 ; Lapras
	db $4a, $19, $02, $3b, $41, $39, $7e, $00 ; Articuno
	db $83, $18, $18, $3b, $38, $7e, $5e, $00 ; Kingler
UncGymTeams_bruno:
	db $7e, $01, $01, $88, $59, $41, $19, $00 ; Machamp
	db $2c, $01, $01, $88, $59, $41, $19, $00 ; Hitmonchan
	db $6f, $15, $01, $39, $88, $3b, $59, $00 ; Poliwrath
	db $75, $01, $01, $88, $59, $41, $3b, $00 ; Primeape
	db $2b, $01, $01, $88, $59, $41, $19, $00 ; Hitmonlee
	db $83, $18, $18, $88, $9d, $3b, $5e, $00 ; Rhydon
UncGymTeams_agatha:
	db $0e, $08, $03, $7a, $7c, $3b, $38, $00 ; Gengar
	db $83, $18, $18, $7a, $7c, $3b, $39, $00 ; Beedrill
	db $15, $18, $18, $7a, $7c, $59, $3b, $00 ; Venomoth
	db $83, $18, $18, $7a, $7c, $3b, $59, $00 ; Nidoking
	db $15, $18, $18, $7a, $7c, $59, $3b, $00 ; Weezing
	db $83, $18, $18, $7a, $7c, $3b, $38, $00 ; Muk
UncGymTeams_lance:
	db $42, $1a, $02, $41, $59, $3b, $88, $00 ; Dragonite
	db $83, $18, $18, $41, $3b, $39, $55, $00 ; Butterfree
	db $15, $18, $18, $41, $59, $3b, $7e, $00 ; Zapdos
	db $83, $18, $18, $41, $3b, $59, $7e, $00 ; Fearow
	db $15, $18, $18, $41, $3b, $59, $7e, $00 ; Pidgeot
	db $83, $18, $18, $41, $3b, $59, $7e, $00 ; Aerodactyl
UncGymTeams_champion:
	db $01, $04, $05, $59, $9d, $41, $22, $00 ; Rhydon
	db $0e, $08, $03, $7a, $7c, $3b, $38, $00 ; Gengar
	db $83, $18, $18, $7c, $41, $3a, $59, $00 ; Blastoise
	db $15, $18, $18, $4b, $29, $3b, $7e, $00 ; Arcanine
	db $83, $18, $18, $7e, $3b, $39, $5e, $00 ; Exeggutor
	db $15, $18, $18, $19, $4b, $7e, $59, $00 ; Alakazam
ELIF DEF(_BLUE)
UncGymTeams:
	db OPP_BROCK, 1
	dw UncGymTeams_brock
	db OPP_MISTY, 1
	dw UncGymTeams_misty
	db OPP_LT_SURGE, 1
	dw UncGymTeams_lt_surge
	db OPP_ERIKA, 1
	dw UncGymTeams_erika
	db OPP_KOGA, 1
	dw UncGymTeams_koga
	db OPP_SABRINA, 1
	dw UncGymTeams_sabrina
	db OPP_BLAINE, 1
	dw UncGymTeams_blaine
	db OPP_GIOVANNI, 3
	dw UncGymTeams_giovanni
	db OPP_LORELEI, 1
	dw UncGymTeams_lorelei
	db OPP_BRUNO, 1
	dw UncGymTeams_bruno
	db OPP_AGATHA, 1
	dw UncGymTeams_agatha
	db OPP_LANCE, 1
	dw UncGymTeams_lance
	db OPP_RIVAL3, 0
	dw UncGymTeams_champion
	db 0
UncGymTeams_brock:
	db $5b, $05, $15, $9d, $38, $59, $41, $00 ; Kabutops
	db $01, $04, $05, $59, $9d, $41, $26, $00 ; Rhydon
	db $63, $05, $15, $9d, $39, $3b, $5e, $00 ; Omastar
	db $ab, $05, $02, $9d, $41, $59, $3b, $00 ; Aerodactyl
	db $22, $05, $04, $9d, $59, $3b, $41, $00 ; Onix
	db $31, $05, $04, $9d, $59, $41, $19, $00 ; Golem
UncGymTeams_misty:
	db $8a, $15, $15, $39, $41, $59, $9d, $00 ; Kingler
	db $5b, $05, $15, $9d, $39, $59, $41, $00 ; Kabutops
	db $13, $15, $19, $39, $3b, $7e, $5e, $00 ; Lapras
	db $6f, $15, $01, $39, $88, $3b, $59, $00 ; Poliwrath
	db $08, $15, $18, $38, $5e, $7e, $3b, $00 ; Slowbro
	db $16, $15, $02, $39, $41, $59, $3b, $00 ; Gyarados
UncGymTeams_lt_surge:
	db $36, $17, $17, $55, $7e, $38, $5e, $00 ; Magneton
	db $8d, $17, $17, $55, $7e, $39, $5e, $00 ; Electrode
	db $35, $17, $17, $55, $59, $3b, $7e, $00 ; Electabuzz
	db $4b, $17, $02, $55, $41, $3b, $59, $00 ; Zapdos
	db $55, $17, $17, $55, $59, $3b, $35, $00 ; Raichu
	db $68, $17, $17, $55, $3b, $38, $7e, $00 ; Jolteon
UncGymTeams_erika:
	db $2e, $07, $16, $29, $4b, $9d, $59, $00 ; Parasect
	db $0a, $16, $18, $4b, $5e, $3b, $7e, $00 ; Exeggutor
	db $1e, $16, $16, $4b, $3b, $7e, $5e, $00 ; Tangela
	db $9a, $16, $03, $4b, $7c, $3b, $59, $00 ; Venusaur
	db $bb, $16, $03, $4b, $7c, $3b, $59, $00 ; Vileplume
	db $be, $16, $03, $4b, $7c, $59, $3b, $00 ; Victreebel
UncGymTeams_koga:
	db $82, $03, $02, $7c, $41, $59, $3b, $00 ; Golbat
	db $2d, $03, $03, $7c, $59, $3b, $7e, $00 ; Arbok
	db $77, $07, $03, $29, $7c, $3b, $38, $00 ; Venomoth
	db $8f, $03, $03, $7c, $59, $3b, $35, $00 ; Weezing
	db $72, $07, $03, $29, $7c, $59, $41, $00 ; Beedrill
	db $88, $03, $03, $7c, $59, $3b, $41, $00 ; Muk
UncGymTeams_sabrina:
	db $95, $18, $18, $5e, $3b, $7e, $39, $00 ; Alakazam
	db $48, $19, $18, $3b, $5e, $7e, $38, $00 ; Jynx
	db $15, $18, $18, $5e, $3b, $59, $7e, $00 ; Mew
	db $98, $15, $18, $39, $5e, $3b, $7e, $00 ; Starmie
	db $08, $15, $18, $38, $5e, $3b, $7e, $00 ; Slowbro
	db $83, $18, $18, $5e, $3b, $7e, $39, $00 ; Mewtwo
UncGymTeams_blaine:
	db $33, $14, $14, $7e, $59, $3b, $55, $00 ; Magmar
	db $14, $14, $14, $35, $59, $3b, $41, $00 ; Arcanine
	db $a4, $14, $14, $7e, $59, $3b, $55, $00 ; Rapidash
	db $b4, $14, $02, $7e, $41, $59, $3b, $00 ; Charizard
	db $53, $14, $14, $7e, $3b, $59, $55, $00 ; Ninetales
	db $49, $14, $02, $7e, $41, $3b, $59, $00 ; Moltres
UncGymTeams_giovanni:
	db $76, $04, $04, $59, $3b, $7e, $55, $00 ; Dugtrio
	db $91, $04, $04, $59, $41, $3b, $88, $00 ; Marowak
	db $01, $04, $05, $59, $9d, $41, $19, $00 ; Rhydon
	db $07, $03, $04, $7c, $59, $3b, $41, $00 ; Nidoking
	db $22, $05, $04, $9d, $59, $3b, $41, $00 ; Onix
	db $31, $05, $04, $9d, $59, $41, $22, $00 ; Golem
UncGymTeams_lorelei:
	db $48, $19, $18, $3b, $5e, $7e, $38, $00 ; Jynx
	db $78, $15, $19, $38, $3b, $7e, $5e, $00 ; Dewgong
	db $8b, $15, $19, $39, $3b, $59, $35, $00 ; Cloyster
	db $13, $15, $19, $39, $3b, $7e, $5e, $00 ; Lapras
	db $4a, $19, $02, $3b, $41, $39, $7e, $00 ; Articuno
	db $83, $18, $18, $3b, $38, $7e, $5e, $00 ; Kingler
UncGymTeams_bruno:
	db $7e, $01, $01, $88, $59, $41, $19, $00 ; Machamp
	db $2c, $01, $01, $88, $59, $41, $19, $00 ; Hitmonchan
	db $6f, $15, $01, $39, $88, $3b, $59, $00 ; Poliwrath
	db $75, $01, $01, $88, $59, $41, $3b, $00 ; Primeape
	db $2b, $01, $01, $88, $59, $41, $19, $00 ; Hitmonlee
	db $83, $18, $18, $88, $9d, $3b, $5e, $00 ; Rhydon
UncGymTeams_agatha:
	db $0e, $08, $03, $7a, $7c, $3b, $38, $00 ; Gengar
	db $83, $18, $18, $7a, $7c, $3b, $39, $00 ; Beedrill
	db $15, $18, $18, $7a, $7c, $59, $3b, $00 ; Venomoth
	db $83, $18, $18, $7a, $7c, $3b, $59, $00 ; Nidoking
	db $15, $18, $18, $7a, $7c, $59, $3b, $00 ; Weezing
	db $83, $18, $18, $7a, $7c, $3b, $38, $00 ; Muk
UncGymTeams_lance:
	db $42, $1a, $02, $41, $59, $3b, $88, $00 ; Dragonite
	db $83, $18, $18, $41, $3b, $39, $55, $00 ; Butterfree
	db $15, $18, $18, $41, $59, $3b, $7e, $00 ; Zapdos
	db $83, $18, $18, $41, $3b, $59, $7e, $00 ; Fearow
	db $15, $18, $18, $41, $3b, $59, $7e, $00 ; Pidgeot
	db $83, $18, $18, $41, $3b, $59, $7e, $00 ; Aerodactyl
UncGymTeams_champion:
	db $01, $04, $05, $59, $9d, $41, $22, $00 ; Rhydon
	db $0e, $08, $03, $7a, $7c, $3b, $38, $00 ; Gengar
	db $83, $18, $18, $7c, $41, $3a, $59, $00 ; Blastoise
	db $15, $18, $18, $4b, $29, $3b, $7e, $00 ; Arcanine
	db $83, $18, $18, $7e, $3b, $39, $5e, $00 ; Exeggutor
	db $15, $18, $18, $19, $4b, $7e, $59, $00 ; Alakazam
ENDC

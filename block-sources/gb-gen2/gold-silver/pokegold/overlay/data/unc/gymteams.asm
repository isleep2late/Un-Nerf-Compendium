IF DEF(_GOLD)
UNCGymTeams:
	db FALKNER, 1
	dw UNCGymTeams_falkner
	db BUGSY, 1
	dw UNCGymTeams_bugsy
	db WHITNEY, 1
	dw UNCGymTeams_whitney
	db MORTY, 1
	dw UNCGymTeams_morty
	db CHUCK, 1
	dw UNCGymTeams_chuck
	db JASMINE, 1
	dw UNCGymTeams_jasmine
	db PRYCE, 1
	dw UNCGymTeams_pryce
	db CLAIR, 1
	dw UNCGymTeams_clair
	db WILL, 1
	dw UNCGymTeams_will
	db KOGA, 1
	dw UNCGymTeams_koga
	db BRUNO, 1
	dw UNCGymTeams_bruno
	db KAREN, 1
	dw UNCGymTeams_karen
	db CHAMPION, 1
	dw UNCGymTeams_champion
	db LT_SURGE, 1
	dw UNCGymTeams_lt_surge
	db SABRINA, 1
	dw UNCGymTeams_sabrina
	db ERIKA, 1
	dw UNCGymTeams_erika
	db JANINE, 1
	dw UNCGymTeams_janine
	db MISTY, 1
	dw UNCGymTeams_misty
	db BROCK, 1
	dw UNCGymTeams_brock
	db BLAINE, 1
	dw UNCGymTeams_blaine
	db BLUE, 1
	dw UNCGymTeams_blue
	db RED, 1
	dw UNCGymTeams_red
	db 0
UNCGymTeams_falkner:
	db $8e, $ae, $9d, $b1, $59, $e0 ; Aerodactyl
	db $55, $68, $19, $b1, $59, $e0 ; Dodrio
	db $b0, $54, $26, $b1, $38, $7e ; Togetic
	db $0c, $8b, $e0, $b1, $39, $7e ; Butterfree
	db $e3, $8f, $e7, $b1, $59, $e0 ; Skarmory
	db $16, $68, $26, $b1, $59, $e0 ; Fearow
UNCGymTeams_bugsy:
	db $7f, $92, $e0, $59, $b1, $ee ; Pinsir
	db $a8, $ae, $e0, $bc, $59, $b1 ; Ariados
	db $0c, $54, $e0, $b1, $38, $55 ; Butterfree
	db $cd, $92, $e0, $e7, $59, $b1 ; Forretress
	db $a6, $77, $e0, $b1, $3a, $7e ; Ledian
	db $d6, $ae, $e0, $ee, $59, $b1 ; Heracross
UNCGymTeams_whitney:
	db $d9, $ae, $26, $59, $e0, $b1 ; Ursaring
	db $80, $54, $26, $59, $e0, $b1 ; Tauros
	db $b0, $54, $26, $b1, $39, $7e ; Togetic
	db $a4, $68, $26, $b1, $3a, $7e ; Noctowl
	db $f2, $aa, $26, $7e, $38, $55 ; Blissey
	db $e9, $ae, $26, $7e, $3a, $59 ; Porygon2
UNCGymTeams_morty:
	db $5e, $6d, $f7, $bc, $7e, $38 ; Gengar
	db $c8, $71, $f7, $7e, $3a, $38 ; Misdreavus
	db $96, $71, $f7, $5e, $7e, $39 ; Mewtwo
	db $fa, $8a, $f7, $7e, $b1, $59 ; Ho-Oh
	db $95, $90, $f7, $e1, $b1, $59 ; Dragonite
	db $f9, $92, $f7, $5e, $b1, $59 ; Lugia
UNCGymTeams_chuck:
	db $39, $54, $ee, $59, $b1, $e0 ; Primeape
	db $6a, $54, $ee, $59, $b1, $f7 ; Hitmonlee
	db $6b, $92, $ee, $59, $b1, $e0 ; Hitmonchan
	db $ed, $92, $ee, $59, $b1, $e0 ; Hitmontop
	db $3e, $6d, $38, $ee, $b1, $59 ; Poliwrath
	db $d6, $6d, $e0, $ee, $59, $b1 ; Heracross
UNCGymTeams_jasmine:
	db $cd, $58, $e0, $e7, $59, $b1 ; Forretress
	db $d4, $92, $e0, $e7, $59, $b1 ; Scizor
	db $52, $6c, $55, $e7, $dd, $39 ; Magneton
	db $e3, $92, $e7, $b1, $59, $e0 ; Skarmory
	db $d0, $6d, $e7, $59, $e0, $b1 ; Steelix
	db $96, $ae, $e7, $5e, $7e, $3a ; Mewtwo
UNCGymTeams_pryce:
	db $dd, $6b, $3a, $59, $e0, $b1 ; Piloswine
	db $d7, $66, $f2, $3a, $59, $ee ; Sneasel
	db $7c, $60, $3a, $5e, $7e, $39 ; Jynx
	db $90, $4d, $3a, $b1, $59, $e0 ; Articuno
	db $83, $92, $39, $3a, $7e, $e0 ; Lapras
	db $e1, $6d, $3a, $b1, $59, $e0 ; Delibird
UNCGymTeams_clair:
	db $95, $90, $e1, $b1, $59, $e0 ; Dragonite
	db $e6, $6d, $38, $e1, $dd, $59 ; Kingdra
	db $f9, $90, $e1, $5e, $b1, $59 ; Lugia
	db $92, $4d, $e1, $7e, $b1, $59 ; Moltres
	db $97, $92, $e1, $5e, $7e, $38 ; Mew
	db $f8, $7d, $e1, $9d, $f2, $59 ; Tyranitar
UNCGymTeams_will:
	db $cb, $68, $26, $5e, $7e, $38 ; Girafarig
	db $b2, $4d, $5e, $b1, $59, $3a ; Xatu
	db $fb, $6d, $5e, $ca, $7e, $e0 ; Celebi
	db $c7, $54, $38, $5e, $7e, $3a ; Slowking
	db $f9, $4d, $5e, $b1, $59, $3a ; Lugia
	db $41, $92, $5e, $7e, $39, $55 ; Alakazam
UNCGymTeams_koga:
	db $03, $ae, $ca, $bc, $7e, $59 ; Venusaur
	db $a9, $6d, $bc, $b1, $59, $e0 ; Crobat
	db $49, $5f, $38, $bc, $7e, $55 ; Tentacruel
	db $5e, $6d, $f7, $bc, $7e, $3a ; Gengar
	db $31, $ae, $e0, $bc, $39, $7e ; Venomoth
	db $1f, $4c, $bc, $59, $e0, $b1 ; Nidoqueen
UNCGymTeams_bruno:
	db $d6, $ae, $e0, $ee, $59, $b1 ; Heracross
	db $6a, $62, $ee, $59, $b1, $f7 ; Hitmonlee
	db $44, $92, $ee, $59, $b1, $e0 ; Machamp
	db $3e, $5f, $38, $ee, $b1, $59 ; Poliwrath
	db $ed, $54, $ee, $59, $b1, $e0 ; Hitmontop
	db $6b, $92, $ee, $b1, $59, $e0 ; Hitmonchan
UNCGymTeams_karen:
	db $f8, $6d, $9d, $f2, $59, $e0 ; Tyranitar
	db $d7, $66, $f2, $3a, $59, $b1 ; Sneasel
	db $e5, $6d, $f2, $7e, $38, $55 ; Houndoom
	db $c6, $92, $f2, $b1, $59, $3a ; Murkrow
	db $c5, $92, $f2, $59, $3a, $ee ; Umbreon
	db $96, $60, $f2, $5e, $dd, $39 ; Mewtwo
UNCGymTeams_champion:
	db $8e, $7d, $f6, $b1, $59, $e0 ; Aerodactyl
	db $90, $77, $3a, $b1, $59, $e0 ; Articuno
	db $f9, $92, $5e, $b1, $59, $3a ; Lugia
	db $fb, $60, $5e, $ca, $7e, $e0 ; Celebi
	db $03, $75, $ca, $bc, $7e, $3a ; Venusaur
	db $87, $54, $55, $dd, $38, $5e ; Jolteon
UNCGymTeams_lt_surge:
	db $b5, $03, $55, $7e, $38, $5e ; Ampharos
	db $7d, $6d, $55, $7e, $59, $3a ; Electabuzz
	db $52, $ae, $55, $e7, $7e, $38 ; Magneton
	db $f3, $6d, $55, $dd, $39, $5e ; Raikou
	db $ab, $5f, $38, $55, $7e, $5e ; Lanturn
	db $87, $92, $55, $35, $38, $5e ; Jolteon
UNCGymTeams_sabrina:
	db $cb, $68, $19, $5e, $7e, $39 ; Girafarig
	db $fb, $60, $5e, $ca, $7e, $e0 ; Celebi
	db $96, $ae, $5e, $7e, $38, $55 ; Mewtwo
	db $c7, $92, $38, $5e, $7e, $55 ; Slowking
	db $f9, $4d, $5e, $b1, $59, $e0 ; Lugia
	db $97, $60, $5e, $59, $3a, $e0 ; Mew
UNCGymTeams_erika:
	db $2f, $54, $e0, $ca, $59, $b1 ; Parasect
	db $2d, $75, $ca, $bc, $59, $3a ; Vileplume
	db $fb, $6d, $5e, $ca, $7e, $e0 ; Celebi
	db $72, $6d, $ca, $7e, $3a, $5e ; Tangela
	db $9a, $ae, $ca, $59, $e0, $b1 ; Meganium
	db $47, $ae, $ca, $bc, $59, $ee ; Victreebel
UNCGymTeams_janine:
	db $d3, $8b, $39, $bc, $59, $e0 ; Qwilfish
	db $31, $8b, $e0, $bc, $7e, $38 ; Venomoth
	db $5e, $71, $f7, $bc, $38, $7e ; Gengar
	db $49, $92, $38, $bc, $7e, $3a ; Tentacruel
	db $59, $77, $bc, $59, $e0, $b1 ; Muk
	db $a8, $54, $e0, $bc, $59, $b1 ; Ariados
UNCGymTeams_misty:
	db $77, $03, $39, $59, $e0, $b1 ; Seaking
	db $3e, $62, $39, $ee, $b1, $59 ; Poliwrath
	db $ba, $00, $39, $7e, $5e, $3a ; Politoed
	db $09, $00, $38, $7e, $55, $e0 ; Blastoise
	db $ab, $6c, $39, $55, $35, $5e ; Lanturn
	db $63, $03, $39, $e0, $59, $b1 ; Kingler
UNCGymTeams_brock:
	db $8e, $7d, $9d, $b1, $59, $e0 ; Aerodactyl
	db $4c, $92, $9d, $59, $e0, $b1 ; Golem
	db $de, $77, $38, $9d, $e0, $59 ; Corsola
	db $db, $77, $dd, $9d, $3a, $5e ; Magcargo
	db $d5, $54, $e0, $9d, $59, $3a ; Shuckle
	db $70, $7d, $59, $9d, $e0, $b1 ; Rhydon
UNCGymTeams_blaine:
	db $fa, $8a, $7e, $b1, $59, $e0 ; Ho-Oh
	db $92, $4d, $dd, $b1, $38, $55 ; Moltres
	db $3b, $6d, $7e, $59, $3a, $e0 ; Arcanine
	db $4e, $6d, $7e, $59, $e0, $3a ; Rapidash
	db $9d, $8a, $7e, $38, $5e, $3a ; Typhlosion
	db $f4, $ae, $dd, $59, $e0, $3a ; Entei
UNCGymTeams_blue:
	db $97, $54, $5e, $7e, $39, $e0 ; Mew
	db $b5, $6c, $55, $7e, $38, $5e ; Ampharos
	db $6a, $62, $ee, $59, $e0, $b1 ; Hitmonlee
	db $91, $6c, $55, $b1, $39, $7e ; Zapdos
	db $82, $6d, $39, $b1, $59, $e0 ; Gyarados
	db $83, $54, $39, $3a, $59, $dd ; Lapras
UNCGymTeams_red:
	db $fb, $60, $5e, $ca, $7e, $e0 ; Celebi
	db $fa, $92, $7e, $b1, $59, $e0 ; Ho-Oh
	db $95, $ae, $e1, $b1, $59, $e0 ; Dragonite
	db $88, $8a, $7e, $59, $e0, $3a ; Flareon
	db $73, $68, $26, $59, $e0, $b1 ; Kangaskhan
	db $e8, $77, $59, $e0, $b1, $ee ; Donphan
ELIF DEF(_SILVER)
UNCGymTeams:
	db FALKNER, 1
	dw UNCGymTeams_falkner
	db BUGSY, 1
	dw UNCGymTeams_bugsy
	db WHITNEY, 1
	dw UNCGymTeams_whitney
	db MORTY, 1
	dw UNCGymTeams_morty
	db CHUCK, 1
	dw UNCGymTeams_chuck
	db JASMINE, 1
	dw UNCGymTeams_jasmine
	db PRYCE, 1
	dw UNCGymTeams_pryce
	db CLAIR, 1
	dw UNCGymTeams_clair
	db WILL, 1
	dw UNCGymTeams_will
	db KOGA, 1
	dw UNCGymTeams_koga
	db BRUNO, 1
	dw UNCGymTeams_bruno
	db KAREN, 1
	dw UNCGymTeams_karen
	db CHAMPION, 1
	dw UNCGymTeams_champion
	db LT_SURGE, 1
	dw UNCGymTeams_lt_surge
	db SABRINA, 1
	dw UNCGymTeams_sabrina
	db ERIKA, 1
	dw UNCGymTeams_erika
	db JANINE, 1
	dw UNCGymTeams_janine
	db MISTY, 1
	dw UNCGymTeams_misty
	db BROCK, 1
	dw UNCGymTeams_brock
	db BLAINE, 1
	dw UNCGymTeams_blaine
	db BLUE, 1
	dw UNCGymTeams_blue
	db RED, 1
	dw UNCGymTeams_red
	db 0
UNCGymTeams_falkner:
	db $82, $5f, $39, $b1, $ee, $59 ; Gyarados
	db $8e, $7d, $9d, $b1, $59, $e0 ; Aerodactyl
	db $b0, $aa, $26, $b1, $3a, $7e ; Togetic
	db $91, $92, $55, $b1, $39, $7e ; Zapdos
	db $e3, $ae, $e7, $b1, $59, $e0 ; Skarmory
	db $16, $68, $26, $b1, $59, $e0 ; Fearow
UNCGymTeams_bugsy:
	db $d6, $58, $e0, $ee, $59, $b1 ; Heracross
	db $0f, $51, $e0, $bc, $59, $b1 ; Beedrill
	db $0c, $54, $e0, $b1, $3a, $7e ; Butterfree
	db $2f, $92, $e0, $ca, $59, $b1 ; Parasect
	db $d5, $ae, $e0, $9d, $59, $3a ; Shuckle
	db $7f, $6d, $e0, $59, $b1, $ee ; Pinsir
UNCGymTeams_whitney:
	db $14, $00, $26, $59, $e0, $b1 ; Raticate
	db $f1, $03, $26, $59, $e0, $b1 ; Miltank
	db $b0, $4d, $26, $b1, $38, $7e ; Togetic
	db $e9, $92, $26, $3a, $59, $7e ; Porygon2
	db $f2, $ae, $26, $7e, $3a, $39 ; Blissey
	db $ce, $00, $26, $59, $3a, $b1 ; Dunsparce
UNCGymTeams_morty:
	db $5e, $6d, $f7, $bc, $dd, $3a ; Gengar
	db $c8, $6d, $f7, $7e, $39, $55 ; Misdreavus
	db $fa, $92, $f7, $dd, $b1, $59 ; Ho-Oh
	db $f9, $92, $f7, $5e, $b1, $59 ; Lugia
	db $91, $71, $f7, $55, $b1, $39 ; Zapdos
	db $97, $60, $f7, $5e, $7e, $38 ; Mew
UNCGymTeams_chuck:
	db $44, $62, $ee, $59, $e0, $b1 ; Machamp
	db $6b, $ae, $ee, $59, $b1, $e0 ; Hitmonchan
	db $6a, $54, $ee, $59, $b1, $f7 ; Hitmonlee
	db $39, $62, $ee, $59, $b1, $e0 ; Primeape
	db $d6, $92, $e0, $ee, $59, $b1 ; Heracross
	db $3e, $5f, $38, $ee, $b1, $59 ; Poliwrath
UNCGymTeams_jasmine:
	db $cd, $92, $e0, $e7, $59, $b1 ; Forretress
	db $d4, $58, $e0, $e7, $59, $b1 ; Scizor
	db $52, $92, $55, $e7, $dd, $39 ; Magneton
	db $d0, $6d, $e7, $59, $e0, $b1 ; Steelix
	db $e3, $6d, $e7, $b1, $59, $e0 ; Skarmory
	db $f9, $ae, $e7, $5e, $b1, $59 ; Lugia
UNCGymTeams_pryce:
	db $dd, $6d, $3a, $59, $e0, $b1 ; Piloswine
	db $d7, $6b, $f2, $3a, $59, $b1 ; Sneasel
	db $e1, $92, $3a, $b1, $59, $f2 ; Delibird
	db $90, $6b, $3a, $b1, $59, $e0 ; Articuno
	db $83, $92, $38, $3a, $7e, $e0 ; Lapras
	db $5b, $5f, $38, $3a, $59, $e0 ; Cloyster
UNCGymTeams_clair:
	db $95, $4d, $e1, $b1, $59, $e0 ; Dragonite
	db $e6, $90, $38, $e1, $7e, $e0 ; Kingdra
	db $96, $6d, $e1, $5e, $dd, $38 ; Mewtwo
	db $fa, $8a, $e1, $dd, $b1, $59 ; Ho-Oh
	db $fb, $90, $e1, $5e, $ca, $7e ; Celebi
	db $f4, $92, $e1, $7e, $59, $e0 ; Entei
UNCGymTeams_will:
	db $cb, $60, $26, $5e, $7e, $38 ; Girafarig
	db $7c, $6d, $3a, $5e, $dd, $39 ; Jynx
	db $96, $92, $5e, $7e, $3a, $39 ; Mewtwo
	db $fb, $75, $5e, $ca, $7e, $3a ; Celebi
	db $f9, $60, $5e, $b1, $59, $3a ; Lugia
	db $b2, $54, $5e, $b1, $38, $7e ; Xatu
UNCGymTeams_koga:
	db $22, $4c, $bc, $59, $3a, $e0 ; Nidoking
	db $59, $77, $bc, $59, $b1, $e0 ; Muk
	db $5e, $51, $f7, $bc, $7e, $38 ; Gengar
	db $49, $92, $39, $bc, $35, $3a ; Tentacruel
	db $d3, $03, $39, $bc, $59, $e0 ; Qwilfish
	db $a9, $6d, $bc, $b1, $59, $e0 ; Crobat
UNCGymTeams_bruno:
	db $44, $92, $ee, $b1, $59, $f7 ; Machamp
	db $3e, $62, $38, $ee, $b1, $59 ; Poliwrath
	db $6b, $62, $ee, $b1, $59, $e0 ; Hitmonchan
	db $ed, $6d, $ee, $59, $b1, $e0 ; Hitmontop
	db $d6, $92, $e0, $ee, $59, $b1 ; Heracross
	db $6a, $54, $ee, $59, $b1, $e0 ; Hitmonlee
UNCGymTeams_karen:
	db $c6, $ae, $f2, $b1, $59, $3a ; Murkrow
	db $d7, $ae, $f2, $3a, $59, $b1 ; Sneasel
	db $e5, $6d, $f2, $7e, $39, $3a ; Houndoom
	db $f8, $66, $9d, $f2, $59, $e0 ; Tyranitar
	db $c5, $66, $f2, $59, $3a, $b1 ; Umbreon
	db $96, $60, $f2, $5e, $7e, $3a ; Mewtwo
UNCGymTeams_champion:
	db $95, $90, $e1, $b1, $59, $e0 ; Dragonite
	db $3b, $8a, $7e, $59, $e0, $3a ; Arcanine
	db $06, $8b, $7e, $b1, $38, $55 ; Charizard
	db $03, $92, $ca, $bc, $7e, $3a ; Venusaur
	db $d4, $8f, $e0, $e7, $59, $b1 ; Scizor
	db $87, $77, $55, $7e, $39, $5e ; Jolteon
UNCGymTeams_lt_surge:
	db $65, $92, $55, $dd, $38, $5e ; Electrode
	db $1a, $6d, $55, $59, $e0, $7e ; Raichu
	db $87, $ae, $55, $7e, $38, $5e ; Jolteon
	db $91, $4d, $57, $b1, $39, $35 ; Zapdos
	db $ab, $5f, $39, $55, $7e, $5e ; Lanturn
	db $f3, $6c, $55, $7e, $39, $5e ; Raikou
UNCGymTeams_sabrina:
	db $cb, $68, $26, $5e, $7e, $38 ; Girafarig
	db $97, $92, $5e, $7e, $39, $e0 ; Mew
	db $c4, $54, $5e, $3a, $dd, $38 ; Espeon
	db $c9, $8b, $5e, $7e, $38, $e0 ; Unown
	db $61, $54, $5e, $7e, $59, $3b ; Hypno
	db $b2, $03, $5e, $b1, $38, $7e ; Xatu
UNCGymTeams_erika:
	db $03, $ae, $ca, $bc, $35, $59 ; Venusaur
	db $47, $6d, $ca, $bc, $59, $7e ; Victreebel
	db $b6, $ae, $ca, $7e, $59, $3a ; Bellossom
	db $72, $92, $ca, $7e, $3a, $5e ; Tangela
	db $bd, $03, $ca, $b1, $59, $e0 ; Jumpluff
	db $2f, $58, $e0, $ca, $59, $b1 ; Parasect
UNCGymTeams_janine:
	db $0f, $77, $e0, $bc, $59, $b1 ; Beedrill
	db $47, $75, $ca, $bc, $59, $e0 ; Victreebel
	db $49, $5f, $38, $bc, $35, $55 ; Tentacruel
	db $5e, $71, $f7, $bc, $35, $39 ; Gengar
	db $1f, $92, $bc, $59, $3a, $b1 ; Nidoqueen
	db $a8, $ae, $e0, $bc, $59, $b1 ; Ariados
UNCGymTeams_misty:
	db $63, $8b, $38, $59, $e0, $b1 ; Kingler
	db $77, $8b, $38, $59, $e0, $b1 ; Seaking
	db $37, $92, $38, $7e, $55, $5e ; Golduck
	db $09, $03, $38, $7e, $59, $55 ; Blastoise
	db $57, $6b, $39, $3a, $59, $e0 ; Dewgong
	db $8d, $7d, $9d, $39, $e0, $59 ; Kabutops
UNCGymTeams_brock:
	db $8d, $ae, $9d, $38, $59, $e0 ; Kabutops
	db $f8, $6d, $9d, $f2, $59, $e0 ; Tyranitar
	db $8b, $92, $9d, $38, $35, $55 ; Omastar
	db $de, $7d, $38, $9d, $7e, $5e ; Corsola
	db $d5, $ae, $e0, $9d, $59, $3a ; Shuckle
	db $8e, $92, $9d, $b1, $59, $e0 ; Aerodactyl
UNCGymTeams_blaine:
	db $fa, $92, $7e, $b1, $59, $e0 ; Ho-Oh
	db $3b, $ae, $7e, $59, $3a, $e0 ; Arcanine
	db $88, $54, $7e, $59, $e0, $b1 ; Flareon
	db $26, $8a, $7e, $59, $3a, $e0 ; Ninetales
	db $4e, $54, $7e, $59, $e0, $3a ; Rapidash
	db $db, $7d, $7e, $f6, $3a, $5e ; Magcargo
UNCGymTeams_blue:
	db $5e, $54, $f7, $bc, $7e, $3a ; Gengar
	db $95, $90, $e1, $b1, $59, $ee ; Dragonite
	db $92, $92, $dd, $b1, $38, $3a ; Moltres
	db $82, $5f, $39, $b1, $ee, $59 ; Gyarados
	db $fa, $4d, $dd, $b1, $59, $e0 ; Ho-Oh
	db $65, $00, $55, $7e, $39, $5e ; Electrode
UNCGymTeams_red:
	db $c4, $8b, $5e, $7e, $38, $3a ; Espeon
	db $95, $54, $e1, $b1, $59, $e0 ; Dragonite
	db $5b, $5f, $39, $3a, $59, $ee ; Cloyster
	db $8d, $7d, $9d, $38, $59, $e0 ; Kabutops
	db $8e, $00, $9d, $b1, $59, $e0 ; Aerodactyl
	db $86, $77, $39, $35, $55, $f2 ; Vaporeon
ENDC

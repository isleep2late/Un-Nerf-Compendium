UnNerfOaksLabFaintCheck::
	ld hl, UnNerfOakAfterBattle
	call UnNerfFar3F
	jp z, AllPokemonFainted
	jp OverworldLoopLessDelay.noFaintCheck

UnNerfLoadTileBlockMap::
	call LoadTileBlockMap
	ld hl, UnNerfMapBlocks
UnNerfFar3F:
	ld b, BANK(UnNerfMapBlocks)
	jp Bankswitch

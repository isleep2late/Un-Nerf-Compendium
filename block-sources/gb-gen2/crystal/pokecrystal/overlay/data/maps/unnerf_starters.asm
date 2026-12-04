SECTION "Un-Nerf Stub ElmsLab Starters", ROMX, BANK[$1e]

UnNerfExtraCyndaquil:
	reanchormap
	pokepic CYNDAQUIL
	cry CYNDAQUIL
	waitbutton
	closepokepic
	opentext
	writetext TakeCyndaquilText
	yesorno
	iffalse UnNerfElmsLabNo
	readvar VAR_PARTYCOUNT
	ifequal PARTY_LENGTH, UnNerfElmsLabPartyFull
	disappear ELMSLAB_POKE_BALL1
	writetext ChoseStarterText
	promptbutton
	waitsfx
	getmonname STRING_BUFFER_3, CYNDAQUIL
	writetext ReceivedStarterText
	playsound SFX_CAUGHT_MON
	waitsfx
	promptbutton
	givepoke CYNDAQUIL, 5, BERRY
	closetext
	end

UnNerfExtraTotodile:
	reanchormap
	pokepic TOTODILE
	cry TOTODILE
	waitbutton
	closepokepic
	opentext
	writetext TakeTotodileText
	yesorno
	iffalse UnNerfElmsLabNo
	readvar VAR_PARTYCOUNT
	ifequal PARTY_LENGTH, UnNerfElmsLabPartyFull
	disappear ELMSLAB_POKE_BALL2
	writetext ChoseStarterText
	promptbutton
	waitsfx
	getmonname STRING_BUFFER_3, TOTODILE
	writetext ReceivedStarterText
	playsound SFX_CAUGHT_MON
	waitsfx
	promptbutton
	givepoke TOTODILE, 5, BERRY
	closetext
	end

UnNerfExtraChikorita:
	reanchormap
	pokepic CHIKORITA
	cry CHIKORITA
	waitbutton
	closepokepic
	opentext
	writetext TakeChikoritaText
	yesorno
	iffalse UnNerfElmsLabNo
	readvar VAR_PARTYCOUNT
	ifequal PARTY_LENGTH, UnNerfElmsLabPartyFull
	disappear ELMSLAB_POKE_BALL3
	writetext ChoseStarterText
	promptbutton
	waitsfx
	getmonname STRING_BUFFER_3, CHIKORITA
	writetext ReceivedStarterText
	playsound SFX_CAUGHT_MON
	waitsfx
	promptbutton
	givepoke CHIKORITA, 5, BERRY
	closetext
	end

UnNerfElmsLabNo:
	closetext
	end

UnNerfElmsLabPartyFull:
	writetext UnNerfElmsLabPartyFullText
	waitbutton
	closetext
	end

UnNerfElmsLabPartyFullText:
	text "ELM: Your party"
	line "is full. Make"
	cont "room for it first."
	done

CeladonMansionRoofHouse_Script:
	call EnableAutoTextBoxDrawing
	ret

CeladonMansionRoofHouse_TextPointers:
	def_text_pointers
	dw_const CeladonMansionRoofHouseHikerText,         TEXT_CELADONMANSION_ROOF_HOUSE_HIKER
	dw_const CeladonMansionRoofHouseEeveePokeballText, TEXT_CELADONMANSION_ROOF_HOUSE_EEVEE_POKEBALL

CeladonMansionRoofHouseHikerText:
	text_far _CeladonMansionRoofHouseHikerText
	text_end

CeladonMansionRoofHouseEeveePokeballText:
	text_asm
	lb bc, EEVEE, 25
	call GivePokemon
	jr nc, .party_full
	CheckEvent EVENT_UNNERF_EEVEE_TAKEN_1
	jr nz, .second
	SetEvent EVENT_UNNERF_EEVEE_TAKEN_1
	jr .party_full
.second
	CheckEvent EVENT_UNNERF_EEVEE_TAKEN_2
	jr nz, .hide
	SetEvent EVENT_UNNERF_EEVEE_TAKEN_2
	jr .party_full
.hide
	ld a, TOGGLE_CELADON_MANSION_EEVEE_GIFT
	ld [wToggleableObjectIndex], a
	predef HideObject
.party_full
	jp TextScriptEnd

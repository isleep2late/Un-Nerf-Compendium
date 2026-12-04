; UNC REMATCH: the small pieces that must sit in the bank of the code they
; serve. Each is reached from a same-size hook (call/dw swap), so no retail or
; Un-Nerf byte moves. Addresses come from engine/unc_rematch_layout.inc.

; ---- ReadTrainer and the trainer AI (same bank) ----------------------------
SECTION "UNC Rematch Trainer Bank", ROMX[UNC_RM_TRAINER_ADDR], BANK[UNC_RM_TRAINER_BANK]

ASSERT BANK(ReadTrainer) == BANK(AIEnemyTrainerChooseMoves)

UncRematchReadTrainerStub::
	ASSERT BANK(UncRematchReadTrainerStub) == BANK(ReadTrainer)
	ld a, [wLinkState]
	and a
	jr nz, .link
	farcall UncRematchBuildParty
	ret nc
	pop hl
	jp ReadTrainer.FinishUp
.link
	xor a
	ld [wUncRematchActive], a
	pop hl ; leave ReadTrainer, as retail does in a link battle
	ret

UncRematchAIStub::
	ld a, [wUncRematchActive]
	and a
	ld hl, TrainerClassMoveChoiceModifications
	ret z
	pop hl
	ld hl, UncRematchAIMods
	jp AIEnemyTrainerChooseMoves.readTrainerClassData

UncRematchAIMods:
	unc_rm_ai_mods

; ---- battle core bank ------------------------------------------------------
SECTION "UNC Rematch Battle Bank", ROMX[UNC_RM_BATTLE_ADDR], BANK[UNC_RM_BATTLE_BANK]
ASSERT BANK(LoadEnemyMonData) == BANK(TrainerBattleVictory)
ASSERT BANK(LoadEnemyMonData) == BANK(CriticalHitTest)

UncRematchEnemyMonStub::
	ASSERT BANK(UncRematchEnemyMonStub) == BANK(LoadEnemyMonData)
	farcall UncRematchFixEnemyMon
	ld hl, wEnemyMonLevel
	ret

UncRematchVictoryStub::
	farcall UncRematchVictory
	ld hl, MoneyForWinningText
	ret

; a = species for the critical hit test; a disguise uses its base species'
; base Speed, as Hackmons Cove's Gen 1 pure hackmons does
UncRematchCritStub::
	push hl
	push bc
	ld b, a
	ldh a, [hWhoseTurn]
	and a
	jr z, .keep
	ld a, [wUncRematchActive]
	and a
	jr z, .keep
	ld a, [wIsInBattle]
	cp TRAINER_BATTLE
	jr nz, .keep
	ld a, [wLinkState]
	and a
	jr nz, .keep
	ld a, [wEnemyMonPartyPos]
	ld hl, wEnemyMon1CatchRate
	push bc
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	pop bc
	ld a, [hl]
	and a
	jr nz, .store
.keep
	ld a, b
.store
	ld [wCurSpecies], a
	pop bc
	pop hl
	ret

; ---- talk stubs: one per leader, in the bank of that leader's text ---------
MACRO unc_rm_stub ; \1 leader index, \2 the leader's own text
UncRematchStub_\1::
	ASSERT BANK(UncRematchStub_\1) == BANK(\2)
	text_asm
	ld e, \1
	farcall UncRematchOffer
	jp c, TextScriptEnd
	jp \2 + 1
ENDM

INCLUDE "engine/unc_rematch_stub_sections.inc"

; ---- checksum balance: keeps the global checksum of the base build, so the
; REMATCH add-on shares no byte with any other block ------------------------
SECTION "UNC Rematch Balance", ROMX[UNC_RM_BAL_ADDR], BANK[UNC_RM_BAL_BANK]
IF DEF(UNC_REMATCH_LIVE)
INCLUDE "data/unc_rematch_live_balance.inc"
ELSE
INCLUDE "data/unc_rematch_balance.inc"
ENDC

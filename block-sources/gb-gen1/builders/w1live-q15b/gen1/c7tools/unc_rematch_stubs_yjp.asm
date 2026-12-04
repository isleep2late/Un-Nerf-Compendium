; UNC REMATCH stubs for pokeyellow-jp (Pocket Monsters Pikachu). The ROM has
; almost no free space, so: the ReadTrainer/AI stubs sit in the tail of bank
; $0E's garbage (trimmed only with REMATCH), the battle hooks go through one
; 24-byte trampoline in the unused rst $08-$18 vectors of ROM0, and the talk
; stubs sit in the tails of the map banks' garbage. Addresses: engine/unc_rematch_layout.inc.

SECTION "UNC Rematch Trainer Bank", ROMX[UNC_RM_TRAINER_ADDR], BANK[UNC_RM_TRAINER_BANK]

UncRematchReadTrainerStub::
	ASSERT BANK(UncRematchReadTrainerStub) == BANK(ReadTrainer)
	ld a, [wLinkState]
	and a
	jr nz, .link
	ld hl, UncRematchBuildParty
	ld b, BANK(UncRematchBuildParty)
	call Bankswitch
	ret nc
	pop hl
	jp ReadTrainer.FinishUp
.link
	xor a
	ld [wUncRematchActive], a
	pop hl ; leave ReadTrainer, as retail does in a link battle
	ret

; rematch battles use Lorelei's move-choice entry (1, 2, 3: the strongest set)
UncRematchAIStub::
	ASSERT BANK(UncRematchAIStub) == BANK(AIEnemyTrainerChooseMoves)
	ld a, [wUncRematchActive]
	and a
	ld hl, TrainerClassMoveChoiceModifications
	ret z
	pop de
	ld b, LORELEI
	jp AIEnemyTrainerChooseMoves.loopTrainerClasses

; the ROM0 parts are in engine/unc_rematch_rom0_a.asm and _b.asm (inside the
; rst8 and rst20 sections of home/header.asm)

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

SECTION "UNC Rematch Balance", ROMX[UNC_RM_BAL_ADDR], BANK[UNC_RM_BAL_BANK]
IF DEF(UNC_REMATCH_LIVE)
INCLUDE "data/unc_rematch_live_balance.inc"
ELSE
INCLUDE "data/unc_rematch_balance.inc"
ENDC

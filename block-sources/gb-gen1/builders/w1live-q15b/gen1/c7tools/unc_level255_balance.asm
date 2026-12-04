; Round 7: checksum balance for the LEVEL255 block. With these bytes the
; LEVEL255 build keeps the base build's global checksum, so the LEVEL255
; add-on and every other block's add-on touch disjoint bytes (any order).
IF DEF(UNC_LEVEL255)
INCLUDE "engine/unc_rematch_layout.inc"
SECTION "UNC Level 255 Balance", ROMX[UNC_L255_BAL_ADDR], BANK[UNC_L255_BAL_BANK]
INCLUDE "data/unc_level255_balance.inc"
ENDC

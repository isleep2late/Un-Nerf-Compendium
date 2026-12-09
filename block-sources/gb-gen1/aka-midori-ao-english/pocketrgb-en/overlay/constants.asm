INCLUDE "charmap.asm"

INCLUDE "macros.asm"

INCLUDE "constants/hardware_constants.asm"
INCLUDE "constants/oam_constants.asm"
INCLUDE "constants/misc_constants.asm"
INCLUDE "constants/gfx_constants.asm"
INCLUDE "constants/input_constants.asm"
INCLUDE "constants/serial_constants.asm"
INCLUDE "constants/script_constants.asm"
INCLUDE "constants/pokemon_constants.asm"
INCLUDE "constants/pokedex_constants.asm"
INCLUDE "constants/pokemon_data_constants.asm"
INCLUDE "constants/trainer_constants.asm"
INCLUDE "constants/type_constants.asm"
INCLUDE "constants/move_constants.asm"
INCLUDE "constants/move_animation_constants.asm"
INCLUDE "constants/move_effect_constants.asm"
INCLUDE "constants/battle_constants.asm"
INCLUDE "constants/item_constants.asm"
INCLUDE "constants/icon_constants.asm"
INCLUDE "constants/sprite_constants.asm"
INCLUDE "constants/sprite_data_constants.asm"
INCLUDE "constants/palette_constants.asm"
INCLUDE "constants/list_constants.asm"
INCLUDE "constants/map_constants.asm"
INCLUDE "constants/map_data_constants.asm"
INCLUDE "constants/map_object_constants.asm"
INCLUDE "constants/hide_show_constants.asm"
INCLUDE "constants/credits_constants.asm"
INCLUDE "constants/audio_constants.asm"
INCLUDE "constants/music_constants.asm"
INCLUDE "constants/tileset_constants.asm"
INCLUDE "constants/event_constants.asm"
INCLUDE "constants/text_constants.asm"
INCLUDE "constants/menu_constants.asm"
INCLUDE "constants/unnerf_switches.asm"
DEF UNC_LEVEL255 EQU 1

; ---------------------------------------------------------------------------
; UNC REMATCH (round 7): post-Champion rematches with every Gym Leader, the
; Elite Four and the Champion; generated hacked teams (rematch/out/<game>.json),
; level ladder 100,100,150,200,250,255 (above 100 only with UNC_LEVEL255),
; the leader's TM again on every win. Ladder and N: engine/unc_rematch_core.asm.
; Comment the next line out to build without it.
DEF UNC_REMATCH EQU 1
; Sub-switch of REMATCH (lane W1): LIVE = each rematch team is generated in
; the game at battle start (rematch/livegen); comment the next line out for
; POOL (the baked round 7 teams).
DEF UNC_REMATCH_LIVE EQU 1
DEF UNC_GYMTEAMS EQU 1
DEF UNC_PCEVENTS EQU 1

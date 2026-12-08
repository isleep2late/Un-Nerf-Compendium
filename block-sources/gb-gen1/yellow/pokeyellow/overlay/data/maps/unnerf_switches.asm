DEF UNNERF_EDGE_POCKETS EQU 1
DEF UNNERF_R16_SURF EQU 0
DEF UNNERF_SOUTH_SEA EQU 0
DEF UNNERF_R16_X0 EQU 13
DEF UNNERF_R16_X1 EQU 24
DEF UNNERF_R16_Y0 EQU 15
DEF UNNERF_R16_Y1 EQU 18
DEF UNNERF_TOGGLE_CLEFAIRY_BALL EQU NUM_TOGGLEABLE_OBJECTS + 2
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

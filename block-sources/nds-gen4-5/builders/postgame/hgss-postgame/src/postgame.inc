// is2l Un-Nerf post-game (HeartGold/SoulSilver): shared script macros.
// Everything here is gated by FLAG_GAME_CLEAR (0x964), the game's own Champion flag.

#include "constants/species.h"
#include "constants/events.h"
#include "constants/flags.h"
#include "constants/items.h"

#ifndef PG_CELEBI_GIFT
#define PG_CELEBI_GIFT 0
#endif

#ifndef PG_JIRACHI_GIFT
#define PG_JIRACHI_GIFT 0
#endif

#ifndef PG_ELM_PAD
#define PG_ELM_PAD 0
#endif

#ifndef PG_ARCEUS_GIFT
#define PG_ARCEUS_GIFT 1
#endif

// Deliveryman post-game gift flags (story-range flags no script or C file references).
#define PGF_ENIGMA_STONE  FLAG_UNK_18E
#define PGF_CELEBI        FLAG_UNK_1B5
#define PGF_JIRACHI       FLAG_UNK_1B6
#define PGF_ARCEUS        FLAG_UNK_231
#define PGF_MANAPHY_EGG   FLAG_UNK_233

// Once-per-visit flags (map-temp flags are cleared on every warp).
#define PGF_VISIT_A       FLAG_MAPTEMP_03A
#define PGF_VISIT_B       FLAG_MAPTEMP_03B

// The native event check, then (after the Champion) a species-only check of the same party slot.
	.macro PgEventTrigger event, slot, res
	FollowerPokeIsEventTrigger \event, \slot, \res
	CheckFlag FLAG_GAME_CLEAR
	GoToIf FALSE, .Lpg_et_done\@
	Compare \res, 0
	GoToIfNe .Lpg_et_done\@
	GetPartyMonSpecies \slot, \res
	.if \event == EVENT_SPIKY_EARED_PICHU
	Compare \res, SPECIES_PICHU
	GoToIfEq .Lpg_et_yes\@
	Compare \res, SPECIES_PIKACHU
	GoToIfEq .Lpg_et_yes\@
	Compare \res, SPECIES_RAICHU
	GoToIfEq .Lpg_et_yes\@
	.elseif \event == EVENT_CELEBI
	Compare \res, SPECIES_CELEBI
	GoToIfEq .Lpg_et_yes\@
	.else
	Compare \res, SPECIES_ARCEUS
	GoToIfEq .Lpg_et_yes\@
	.endif
	SetVar \res, 0
	GoTo .Lpg_et_done\@
.Lpg_et_yes\@:
	SetVar \res, 1
.Lpg_et_done\@:
	.endm

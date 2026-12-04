SECTION "main", ROMX[$4000], BANK[3]
	ld hl, Tab
	ld de, $C000
	call LGR_LG_Generate
	ret
INCLUDE "t_rs.inc"
Tab: INCBIN "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/livegen/tables/red.lgt"

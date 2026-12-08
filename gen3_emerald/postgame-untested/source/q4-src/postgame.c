#include "constants/flags.h"
#include "constants/vars.h"

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

#define SB1_FLAGS_OFFSET 0x1270
#define SB1_VARS_OFFSET 0x139C
#define SB1_ROAMER_ACTIVE_OFFSET (0x31DC + 0x13)
#define TEMP_FLAG_BYTES 4
#define TEMP_VAR_BYTES 32
#define PARTY_MON_SIZE 100
#define MON_DATA_PERSONALITY 0
#define MON_DATA_SPECIES 11

extern u8 *gSaveBlock1Ptr;
extern u16 gSpecialVar_0x8004;
extern u8 gPlayerParty[];
extern const u16 PG_RegenFlags[];

#include "pg_funcs.h"

#define FlagGet ((u8 (*)(u16))PG_ADDR_FlagGet)
#define FlagClear ((u8 (*)(u16))PG_ADDR_FlagClear)
#define VarGet ((u16 (*)(u16))PG_ADDR_VarGet)
#define InitRoamer ((void (*)(void))PG_ADDR_InitRoamer)
#define GetMonData2 ((u32 (*)(void *, int))PG_ADDR_GetMonData2)
#define PG_GetMirageRnd ((u32 (*)(void))PG_ADDR_GetMirageRnd)

static void PG_RegenAfterChampion(void)
{
    const u16 *p;

    for (p = PG_RegenFlags; *p != 0xFFFF; p++)
        FlagClear(*p);

#if PG_GIFTS
    if (FlagGet(FLAG_CHOSE_ROOT_FOSSIL) || FlagGet(FLAG_CHOSE_CLAW_FOSSIL))
        FlagClear(FLAG_HIDE_DESERT_UNDERPASS_FOSSIL);
#endif

    if (FlagGet(FLAG_LATIOS_OR_LATIAS_ROAMING) && gSaveBlock1Ptr[SB1_ROAMER_ACTIVE_OFFSET] == 0)
    {
        gSpecialVar_0x8004 = VarGet(VAR_ROAMER_POKEMON) ? 1 : 0;
        InitRoamer();
    }
}

void PG_ClearTempFieldEventData(void)
{
    u8 *sb1 = gSaveBlock1Ptr;
    u32 i;

    for (i = 0; i < TEMP_FLAG_BYTES; i++)
        sb1[SB1_FLAGS_OFFSET + i] = 0;
    for (i = 0; i < TEMP_VAR_BYTES; i++)
        sb1[SB1_VARS_OFFSET + i] = 0;
    FlagClear(FLAG_SYS_ENC_UP_ITEM);
    FlagClear(FLAG_SYS_ENC_DOWN_ITEM);
    FlagClear(FLAG_SYS_USE_STRENGTH);
    FlagClear(FLAG_SYS_CTRL_OBJ_DELETE);
    FlagClear(FLAG_NURSE_UNION_ROOM_REMINDER);

    if (FlagGet(FLAG_SYS_GAME_CLEAR))
        PG_RegenAfterChampion();
}

u8 PG_IsMirageIslandPresentPostgame(void)
{
    u32 rnd;
    int i;

    if (FlagGet(FLAG_SYS_GAME_CLEAR))
        return 1;

    rnd = PG_GetMirageRnd() >> 16;
    for (i = 0; i < 6; i++)
    {
        u8 *mon = gPlayerParty + i * PARTY_MON_SIZE;
        if (GetMonData2(mon, MON_DATA_SPECIES) && (GetMonData2(mon, MON_DATA_PERSONALITY) & 0xFFFF) == rnd)
            return 1;
    }
    return 0;
}

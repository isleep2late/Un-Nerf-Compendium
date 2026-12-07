typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

struct PceGift
{
    u8 mon[100];
    u8 flags;
    u8 pad[3];
};

struct PceTable
{
    u32 magic;
    u32 count;
    u16 vars[8];
    u16 layouts[8];
    u16 entryLayouts;
    u16 allLayouts;
    u32 visitMagic;
    u32 frameTag;
    struct PceGift gifts[];
};

extern const struct PceTable pce_table;
extern const u8 pce_script[];
#ifdef PCE_ONENTRY
extern volatile u32 pce_visit;
#endif

extern u8 *MapHeaderCheckScriptTable(u8 tag);
extern void ScriptContext_SetupScript(const u8 *script);
extern u16 *GetVarPointer(u16 id);
extern u16 Random(void);
extern void SetMonData(void *mon, int field, const void *data);
extern u32 GetMonData2(void *mon, int field);
extern u8 GetSetPokedexFlag(u16 nationalNum, u8 mode);
extern u16 SpeciesToNationalPokedexNum(u16 species);
extern void CompactPartySlots(void);
extern u8 CalculatePlayerPartyCount(void);
extern u8 *StringCopy(u8 *dest, const u8 *src);
extern u8 gPlayerParty[];
extern u8 gPlayerPartyCount;
extern u8 *gSaveBlock2Ptr;
extern u16 gSpecialVar_Result;
extern u8 gMapHeader[];
extern u8 gStringVar1[];
extern const u8 gSpeciesNames[][11];
extern const u8 gText_EggNickname[];
#ifdef PCE_QUESTLOG
extern u8 gQuestLogState;
#endif

static int pce_received(u32 i)
{
    u16 *v = GetVarPointer(pce_table.vars[i >> 4]);
    return (*v >> (i & 15)) & 1;
}

static void __attribute__((unused)) pce_mark(u32 i)
{
    u16 *v = GetVarPointer(pce_table.vars[i >> 4]);
    *v |= (u16)(1 << (i & 15));
}

static u32 pce_left(void)
{
    u32 i, n = 0;
    for (i = 0; i < pce_table.count; i++)
        if (!pce_received(i))
            n++;
    return n;
}

#ifdef PCE_ONENTRY
static int pce_layout_in(u32 n)
{
    u16 id = *(u16 *)(gMapHeader + 0x12);
    u32 i;
    for (i = 0; i < n; i++)
        if (pce_table.layouts[i] == id)
            return 1;
    return 0;
}

static int pce_should_offer(void)
{
    if (!pce_layout_in(pce_table.allLayouts))
    {
        pce_visit = 0;
        return 0;
    }
    if (pce_visit == pce_table.visitMagic)
        return 0;
    if (!pce_layout_in(pce_table.entryLayouts))
        return 0;
    pce_visit = pce_table.visitMagic;
    return pce_left() != 0;
}

u8 pce_TryRunOnFrameMapScript(void)
{
    u8 *ptr;
#ifdef PCE_QUESTLOG
    if (gQuestLogState == 3)
        return 0;
#endif
    ptr = MapHeaderCheckScriptTable(pce_table.frameTag);
    if (ptr)
    {
        ScriptContext_SetupScript(ptr);
        return 1;
    }
#ifdef PCE_QUESTLOG
    if (gQuestLogState >= 2)
        return 0;
#endif
    if (pce_should_offer())
    {
        ScriptContext_SetupScript(pce_script);
        return 1;
    }
    return 0;
}

#endif

void pce_deliver(void)
{
    u32 left, pick, i;
    u8 *mon;
    u16 species;

    left = pce_left();
    if (left == 0)
    {
        gSpecialVar_Result = 0;
        return;
    }
#ifndef PCE_PLANT_NOFULL
    if (gPlayerPartyCount >= 6)
    {
        gSpecialVar_Result = 2;
        return;
    }
#endif
#ifdef PCE_PLANT_FIXEDPICK
    pick = 0;
#else
    pick = ((u32)Random() * left) >> 16;
#endif
    for (i = 0; i < pce_table.count; i++)
    {
        if (pce_received(i))
            continue;
        if (pick == 0)
            break;
        pick--;
    }
    mon = gPlayerParty + 5 * 100;
    {
        const u8 *src = pce_table.gifts[i].mon;
        u32 k;
        for (k = 0; k < 100; k++)
            mon[k] = src[k];
    }
    if (pce_table.gifts[i].flags & 2)
    {
        const u8 *id = gSaveBlock2Ptr + 10;
        u32 newId = id[0] | (id[1] << 8) | (id[2] << 16) | (id[3] << 24);
        u32 *words = (u32 *)mon;
        u32 delta = words[1] ^ newId;
        u32 k;
        words[1] = newId;
        for (k = 8; k < 20; k++)
            words[k] ^= delta;
    }
    if (pce_table.gifts[i].flags & 1)
    {
        SetMonData(mon, 7, gSaveBlock2Ptr);
        SetMonData(mon, 49, gSaveBlock2Ptr + 8);
    }
    species = GetMonData2(mon, 65);
    if (species == 412)
    {
        StringCopy(gStringVar1, gText_EggNickname);
    }
    else
    {
        u16 dex = SpeciesToNationalPokedexNum(species);
        GetSetPokedexFlag(dex, 2);
        GetSetPokedexFlag(dex, 3);
        StringCopy(gStringVar1, gSpeciesNames[species]);
    }
    CompactPartySlots();
    CalculatePlayerPartyCount();
#ifndef PCE_PLANT_NOMARK
    pce_mark(i);
#endif
    gSpecialVar_Result = 1;
}

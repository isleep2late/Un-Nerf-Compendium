typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

#define PGT_SIZE 260
#define NUM_PGT 8
#define TAG_SHIFT 2
#define SLOT_MARK 0xEDB88320u

struct pce4_table {
    u32 magic;
    u32 count;
    u32 pad[2];
};

#ifdef A_NREAD
struct pce4_entry {
    u16 cardId;
    u16 type;
};
#define pce4_Read ((void (*)(void *, int, int, u32, u32))(A_NREAD | 1))
#else
struct pce4_entry {
    u16 cardId;
    u16 type;
    u8 pgt[PGT_SIZE];
};
#endif

extern struct pce4_table pce4_tab;
#define pce4_sMysteryGift (*(u8 **)A_SMG)
#define pce4_Random ((u16 (*)(void))(A_RANDOM | 1))
#define pce4_FreePgt ((int (*)(u8 *, int))(A_FREEINT | 1))

static u8 *mg(void) { return pce4_sMysteryGift; }
static u32 *mark(int s) { return (u32 *)(mg() + 0x100) + s; }
static u8 *pgt(int s) { return mg() + 0x12C + s * PGT_SIZE; }
static int received(int id) { return id < 0 || id > 2046 || ((mg()[id >> 3] >> (id & 7)) & 1); }
static struct pce4_entry *ent(int i) { return (struct pce4_entry *)((u8 *)&pce4_tab + sizeof(struct pce4_table)) + i; }

int pce4_TryGetFirstValidPgtSlot(void)
{
    int s, i, left = 0, pick;
    u16 w;
    u8 *p;
    if (mg() == 0)
        return 0;
    for (s = 0; s < NUM_PGT; s++)
        if (*mark(s) != 0)
            return s + 1;
    if (pce4_tab.magic != 0x34454350)
        return 0;
    for (i = 0; i < (int)pce4_tab.count; i++)
        if (!received(ent(i)->cardId))
            left++;
    if (left == 0)
        return 0;
    pick = (int)(((u32)pce4_Random() * (u32)left) >> 16);
    for (i = 0; i < (int)pce4_tab.count; i++) {
        if (received(ent(i)->cardId))
            continue;
        if (pick-- == 0)
            break;
    }
    p = pgt(0);
#ifdef A_NREAD
    pce4_Read(p, NARC_ID, NARC_FILE, (u32)i * PGT_SIZE, PGT_SIZE);
#else
    for (s = 0; s < PGT_SIZE; s++)
        p[s] = ent(i)->pgt[s];
#endif
    w = (u16)((ent(i)->cardId + 1) << TAG_SHIFT);
    p[2] = (u8)w;
    p[3] = (u8)(w >> 8);
    *mark(0) = SLOT_MARK;
    return 1;
}

int pce4_FreePgtSlot(int idx)
{
    int t;
    if (mg() == 0)
        return 0;
    if (idx >= 1 && idx <= NUM_PGT) {
        t = (pgt(idx - 1)[2] | (pgt(idx - 1)[3] << 8)) >> TAG_SHIFT;
        if (t > 0 && t <= 2047)
            mg()[(t - 1) >> 3] |= (u8)(1 << ((t - 1) & 7));
    }
    return pce4_FreePgt(mg(), idx);
}

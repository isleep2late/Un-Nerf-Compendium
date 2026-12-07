typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

#define PGT_SIZE 260
#define NUM_PGT 8
#define TAG_SHIFT 2
#define NO_CARD_SLOT 3

struct pce4_table {
    u32 magic;
    u32 count;
    u32 pad[2];
};

struct pce4_entry {
    u16 cardId;
    u16 type;
    u8 pgt[PGT_SIZE];
};

extern struct pce4_table pce4_tab;
#define pce4_sMysteryGift (*(u8 **)A_SMG)
#define pce4_Random ((u16 (*)(void))(A_RANDOM | 1))
#define pce4_SetChecksum ((void (*)(int))(A_CHECKSUM | 1))
#define pce4_FreePgtSlotInternal ((int (*)(u8 *, int))(A_FREEINT | 1))
#define pce4_SaveEntry SAVE_ENTRY

static u8 *mg(void) { return pce4_sMysteryGift; }
static u8 *pgt(int s) { return mg() + 256 + s * PGT_SIZE; }
static int received(int id) { return id < 0 || id > 2046 || ((mg()[id >> 3] >> (id & 7)) & 1); }
static struct pce4_entry *ent(int i) { return (struct pce4_entry *)((u8 *)&pce4_tab + sizeof(struct pce4_table)) + i; }
static int occupied(int s)
{
    u16 t = pgt(s)[0] | (pgt(s)[1] << 8);
    return t > 0 && t < TYPE_MAX;
}

int pce4_TryGetFirstValidPgtSlot(void)
{
    int s, i, left = 0, pick;
    u16 w;
    u8 *p;
    if (mg() == 0)
        return -1;
    for (s = 0; s < NUM_PGT; s++)
        if (occupied(s))
            return s;
    if (pce4_tab.magic != 0x34454350)
        return -1;
    for (i = 0; i < (int)pce4_tab.count; i++)
        if (!received(ent(i)->cardId))
            left++;
    if (left == 0)
        return -1;
    pick = (int)(((u32)pce4_Random() * (u32)left) >> 16);
    for (i = 0; i < (int)pce4_tab.count; i++) {
        if (received(ent(i)->cardId))
            continue;
        if (pick-- == 0)
            break;
    }
    p = pgt(0);
    for (s = 0; s < PGT_SIZE; s++)
        p[s] = ent(i)->pgt[s];
    w = (u16)(((ent(i)->cardId + 1) << TAG_SHIFT) | NO_CARD_SLOT);
    p[2] = (u8)w;
    p[3] = (u8)(w >> 8);
    pce4_SetChecksum(pce4_SaveEntry);
    return 0;
}

void pce4_FreePgtSlot(int slot)
{
    int t;
    if (mg() != 0 && slot >= 0 && slot < NUM_PGT) {
        t = (pgt(slot)[2] | (pgt(slot)[3] << 8)) >> TAG_SHIFT;
        if (t > 0 && t <= 2047)
            mg()[(t - 1) >> 3] |= (u8)(1 << ((t - 1) & 7));
    }
    pce4_FreePgtSlotInternal(mg(), slot);
}

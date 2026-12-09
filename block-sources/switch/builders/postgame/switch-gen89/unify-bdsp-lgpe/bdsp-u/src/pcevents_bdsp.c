typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef unsigned long long u64;

__asm__(".text\n.globl is2l_pcev_entry\nis2l_pcev_entry:\n.Lpcev0:\n adr x1, .Lpcev0\n b pcev_main\n");

#define FN(ret, off, ...) ((ret (*)(__VA_ARGS__))(mainb + (off)))
#define GETWORK(n) FN(int, A_GETWORK, int, void *)((n), 0)
#define SETWORK(n, v) FN(void, A_SETWORK, int, int, void *)((n), (int)(v), 0)

typedef struct { u16 id; u8 type, yy, mm, dd; u16 pad[3]; } Card;

static void cinit(u8 *mainb, u64 slot) {
    u8 *k = *(u8 **)(mainb + slot);
    if (k && (k[0x12f] & 2) && !*(u32 *)(k + 0xe0)) FN(void, A_CLASS_INIT, void *)(k);
}

static void mark(u8 *mainb, const u8 *tab, u32 i) {
    const Card *c = (const Card *)(tab + 8 + 12 * i);
    FN(void, A_SETFLAG, int, int, void *)((int)(*(const u32 *)(tab + 4) + i), 1, 0);
    if (c->id <= 0x7ff) FN(void, A_SETONCE, u32, void *)(c->id, 0);
}

__attribute__((used, noinline)) static u64 pcev_main(void *self, u8 *blob) {
    u8 *mainb = blob - CAVE;
    const u8 *tab = blob + TAB_OFF;
    const u8 *data = blob + DATA_OFF;
    u32 nc = *(const u32 *)tab, fb = *(const u32 *)(tab + 4), n = 0, i, k;
    u8 rem[MAXCARDS];
    volatile u64 gd[0x1c];
    u8 *g = (u8 *)gd, *arr, *kl, *pm, *party, *a;
    const Card *c;
    int full, egg, place;
    (void)self;
    k = (u32)GETWORK(W_PARAM0);
    if (k == 1 || k == 2) {
        i = (u32)GETWORK(W_IDX);
        if (i >= nc) { SETWORK(W_TEMP0, 0); return 1; }
        a = (u8 *)data + CARD_SIZE * i + 0x20;
        if (k == 1) {
            mark(mainb, tab, i);
            for (k = 0; k < 7; k++)
                if (*(u16 *)(a + 0x10 * k)) FN(void, A_RECVITEM, u32, void *)(*(u16 *)(a + 0x10 * k), 0);
            return 1;
        }
        k = (u32)GETWORK(W_PARAM1);
        if (k >= 7) { SETWORK(W_TEMP0, 0); return 1; }
        SETWORK(W_TEMP0, *(u16 *)(a + 0x10 * k)); SETWORK(W_TEMP1, *(u16 *)(a + 0x10 * k + 2));
        return 1;
    }
    for (i = 0; i < nc && i < MAXCARDS; i++) {
        c = (const Card *)(tab + 8 + 12 * i);
        if (FN(int, A_GETFLAG, int, void *)((int)(fb + i), 0) & 1) continue;
        if (c->id <= 0x7ff && (FN(int, A_ISRECV, u32, void *)(c->id, 0) & 1)) continue;
        rem[n++] = (u8)i;
    }
    if (!n) { SETWORK(W_ANSWER, 0); return 1; }
    k = (u32)FN(int, A_RANGE, int, int, void *)(0, (int)n, 0);
    if (k >= n) k = 0;
    i = rem[k];
    c = (const Card *)(tab + 8 + 12 * i);
    if (c->type == 2) {
        FN(void, A_INIT_METHOD, u32)(*(u32 *)(mainb + V_IDX_RECV));
        cinit(mainb, S_ITEMWORK);
        a = (u8 *)data + CARD_SIZE * i + 0x20;
        for (k = 0; k < 7; k++) {
            if (!*(u16 *)(a + 0x10 * k)) continue;
            if (!(FN(int, A_ISADDITEM, int, int, void *)(*(u16 *)(a + 0x10 * k), *(u16 *)(a + 0x10 * k + 2), 0) & 1)) {
                SETWORK(W_ANSWER, 6); return 1;
            }
        }
        SETWORK(W_IDX, i); SETWORK(W_ANSWER, 3);
        return 1;
    }
    full = 0;
    if (c->type == 1) {
        party = FN(u8 *, A_PARTY, void *)(0);
        full = FN(int, A_ISFULL, void *, void *)(party, 0) & 1;
        if (full && FN(int, A_BOXSPACE, void *)(0) <= 0) { SETWORK(W_ANSWER, 2); return 1; }
    }
    FN(void, A_INIT_METHOD, u32)(*(u32 *)(mainb + V_IDX_CLEAR));
    FN(void, A_INIT_METHOD, u32)(*(u32 *)(mainb + V_IDX_RECV));
    kl = *(u8 **)(mainb + S_BYTEARR);
    if (!kl) { SETWORK(W_ANSWER, 5); return 1; }
    arr = FN(u8 *, A_ARRAY_NEW, void *, u64)(kl, CARD_SIZE);
    if (!arr) { SETWORK(W_ANSWER, 5); return 1; }
    for (k = 0; k < CARD_SIZE; k++) arr[0x20 + k] = data[CARD_SIZE * i + k];
    for (k = 0; k < 0x1c; k++) gd[k] = 0;
    if (FN(int, A_CONVERT, void *, void *, void *)(arr, g, 0) == 1) { SETWORK(W_ANSWER, 5); return 1; }
    if (c->type == 1) {
        pm = FN(u8 *, A_CREATE, void *, void *)(g + 0x28, 0);
        if (!pm) { SETWORK(W_ANSWER, 5); return 1; }
        egg = FN(int, A_ISEGG, void *, int, void *)(pm, 2, 0) & 1;
        place = FN(int, A_GETMEM, void *, int, void *)(pm, 7, 0);
        if (egg) {
            FN(void, A_EGGTAKEN, void *, void *, int, void *)(pm, FN(void *, A_STATUS, void *)(0), place, 0);
        } else {
            FN(void, A_DISTRIB, void *, int, int, int, int, void *)(pm, place, c->yy, c->mm, c->dd, 0);
            cinit(mainb, S_ZUKAN);
            FN(void, A_ZUKAN, void *, int, void *)(pm, 3, 0);
        }
        if (full) {
            volatile int tray = 0, pos = 0;
            FN(void, A_BOXPUT, void *, void *, void *, void *)(pm, (void *)&tray, (void *)&pos, 0);
        } else {
            FN(void, A_ADDMEMBER, void *, void *, void *)(FN(u8 *, A_PARTY, void *)(0), pm, 0);
        }
        mark(mainb, tab, i);
        SETWORK(W_TEMP0, FN(int, A_GETMONS, void *, void *)(pm, 0));
        SETWORK(W_TEMP1, egg); SETWORK(W_TEMP2, full); SETWORK(W_ANSWER, 1);
        return 1;
    }
    if (c->type == 4) {
        a = *(u8 **)(g + ((FN(int, A_SEX, void *)(0) & 1) ? 0xa8 : 0xb0));
        if (!a) { SETWORK(W_ANSWER, 5); return 1; }
        n = *(u32 *)(a + 0x18);
        for (k = 0; k < n; k++) FN(void, A_RECVDRESS, u32, void *)(*(u32 *)(a + 0x20 + 4 * k), 0);
        mark(mainb, tab, i);
        SETWORK(W_ANSWER, 4);
        return 1;
    }
    if (c->type == 6) {
        a = *(u8 **)(g + 0xc8);
        if (!a || !*(u8 **)(mainb + S_UGITEM)) { SETWORK(W_ANSWER, 5); return 1; }
        n = *(u32 *)(a + 0x18);
        cinit(mainb, S_UGITEM);
        for (k = 0; k < n; k++) {
            u64 e = *(u64 *)(a + 0x20 + 0x10 * k);
            if ((e & 0xffff) && !(FN(int, A_UGISADD, u32, u32, void *)((u32)(e & 0xffff), (u32)((e >> 16) & 0xffff), 0) & 1)) {
                SETWORK(W_ANSWER, 6); return 1;
            }
        }
        for (k = 0; k < n; k++) {
            u64 e = *(u64 *)(a + 0x20 + 0x10 * k);
            if (e & 0xffff) FN(void, A_UGADD, u32, u32, void *)((u32)(e & 0xffff), (u32)((e >> 16) & 0xffff), 0);
        }
        mark(mainb, tab, i);
        SETWORK(W_ANSWER, 4);
        return 1;
    }
    SETWORK(W_ANSWER, 5);
    return 1;
}

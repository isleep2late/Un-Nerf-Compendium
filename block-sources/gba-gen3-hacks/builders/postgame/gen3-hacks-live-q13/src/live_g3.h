/* UNTESTED DRAFT (2026-12-02, lane K3-gen3-hacks-live). LIVE: hackmons sets generated in the game at battle start by
 * the livegen Thumb blob (rematch/livegen/build/gba-thumb/livegen.bin, byte for byte) over the hack's own table
 * (gen3-hacks-live/tables/<hack>.lgt, read from the hack ROM's own data). Included by the three families' block files
 * under -DLIVE. The includer defines: ENEMY (gEnemyParty), PKSIZE (its Pokemon size), struct Rec, rand32() (the game's
 * Random32, or Random() << 16 | Random()), LG_SLOTS (ability slots the hack's ABILITY_NUM takes: 2 or 3).
 * RAM: the 36-byte request is on the stack; the generator writes its 40*n output into the END of gEnemyParty
 * (6*PKSIZE - 40n .. 6*PKSIZE), which the caller has read (levels, species) before the call and rebuilds after it;
 * the records come back as struct Rec on the caller's stack (20 bytes each). Stack: about 0.6 KB with the blob's. */
extern const u8 lg_code[];
extern const u8 lg_table[];
typedef int (*lg_fn)(const void *, const void *, void *, void *, void *);

static u32 lg_rd16(const u8 *p) { return p[0] | (p[1] << 8); }

/* n members (1..6), mode 0 team / 1 facility sets, theme = game type id or 0xFF, flags bit1 = item clause;
 * exsp/nexsp: species already in the party (excluded). Returns the count written to out[] (<= 0: nothing). */
static int live_recs(struct Rec *out, u32 n, u32 mode, u32 theme, u32 flags, const u16 *exsp, u32 nexsp)
{
    u8 req[36];
    u8 *buf = ENEMY + 6 * PKSIZE - 40 * n;
    u32 k, seed;
    int got, i;
    for (k = 0; k < 36; k++)
        req[k] = 0;
    req[0] = (u8)mode;
    req[1] = (u8)theme;
    req[2] = 0xFF;
    req[3] = (u8)n;
    req[4] = (u8)flags;
    if (nexsp > 6)
        nexsp = 6;
    for (k = 0; k < nexsp; k++)
    {
        req[12 + 2 * k] = (u8)exsp[k];
        req[13 + 2 * k] = (u8)(exsp[k] >> 8);
    }
    req[6] = (u8)nexsp;
    seed = rand32();
    req[8] = (u8)seed; req[9] = (u8)(seed >> 8); req[10] = (u8)(seed >> 16); req[11] = (u8)(seed >> 24);
    got = ((lg_fn)((u32)lg_code | 1))(lg_table, req, buf, 0, 0);
    for (i = 0; i < got; i++)
    {
        const u8 *m = buf + 40 * i;
        struct Rec *r = &out[i];
        r->species = (u16)lg_rd16(m + 0);
        r->item = (u16)lg_rd16(m + 14);
        for (k = 0; k < 4; k++)
            r->moves[k] = (u16)lg_rd16(m + 6 + 2 * k);
        for (k = 0; k < 6; k++)
            r->evs[k] = m[26];
        r->nature = m[21] < 25 ? m[21] : 0;
        r->ability = m[20] < LG_SLOTS ? m[20] : 0;
        r->iv = m[25];
        r->friendship = 255;
        for (k = 0; k < 4; k++)
            if (r->moves[k] == 218)        /* Frustration */
                r->friendship = 0;
    }
    return got;
}

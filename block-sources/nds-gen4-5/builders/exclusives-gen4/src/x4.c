typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;
u32 GetMonData(void *mon, int field, void *buf);
void SetMonData(void *mon, int field, void *buf);
int Party_AddMon(void *party, void *mon);
void SetBoxMonData(void *box, int field, void *buf);
extern const u16 x4_tab[];

int x4_add(void *party, void *mon)
{
    u32 sp = GetMonData(mon, 5, 0);
    const u16 *p;
#ifdef ORIGIN
    for (p = x4_tab; p[0]; p++) {
        if (p[0] == sp) {
            u32 v = ORIGIN;
#else
    for (p = x4_tab; p[0]; p += 2) {
        if (p[0] == sp) {
            u32 v = p[1];
#endif
            SetMonData(mon, MET_GAME, &v);
            break;
        }
    }
    return Party_AddMon(party, mon);
}

void x4_cap(void *box, int field, void *buf)
{
    u32 v = GetMonData(box, MET_GAME, 0);
    if (v - 7 < 6)
        return;
    SetBoxMonData(box, field, buf);
}

typedef unsigned int u32;
typedef unsigned short u16;

typedef struct {
    void *data;
    u32 state;
    int slot;
    void *anim[6];
    void *giving;
    void *receiving;
} Env;

extern void *t4_env(void *task);
extern void *t4_fs(void *task);
extern int t4_orig(void *task);
extern void t4_fill(void *fs, void *data, int slot, void *anim, void *giving, void *receiving);
extern void t4_copy(void *src, void *dst);
extern void *t4_party(void *save);
extern void *t4_partymon(void *party, int slot);
extern u32 t4_getvalue(void *mon, int id, void *buf);
extern u16 t4_evotarget(void *party, void *mon, int cls, u16 item, int *method);
extern void t4_heapcreate(u32 parent, u32 id, u32 size);
extern void t4_heapdestroy(u32 id);
extern int t4_evodone(void *evo);
extern void t4_evofree(void *evo);
extern void *t4_options(void *save);
extern int t4_contest(void *save);
extern void *t4_dex(void *save);
extern void *t4_bag(void *save);
extern void *t4_records(void *save);
#ifdef T4_POKETCH
extern void *t4_poketch(void *save);
extern void *t4_evobegin(void *party, void *mon, int species, void *options, int contest, void *dex, void *bag, void *records, void *poketch, int method, int flags, u32 heap);
#else
extern void *t4_evobegin(void *party, void *mon, int species, void *options, int contest, void *dex, void *bag, void *records, int method, int flags, u32 heap);
#endif

#define EVO_HEAP 26
#define EVO_WAIT 0x40

int t4_task(void *task)
{
    Env *e = t4_env(task);
    if (!(e->slot & 0x80))
        return t4_orig(task);
    void *fs = t4_fs(task);
    int slot = e->slot & 0x7F;
    void *save = *(void **)((char *)fs + T4_FS_SAVE);
    if (e->state == 0) {
        t4_fill(fs, e->data, slot, e->anim, e->giving, e->receiving);
        t4_copy(e->giving, e->receiving);
        e->state = 1;
        return 0;
    }
    if (e->state == 4) {
        void *mon = t4_partymon(t4_party(save), slot);
        int method = 0;
        u16 species = t4_evotarget(0, mon, 1, (u16)t4_getvalue(mon, 6, 0), &method);
        if (species) {
            t4_heapcreate(3, EVO_HEAP, 0x30000);
#ifdef T4_POKETCH
            e->anim[0] = t4_evobegin(0, mon, species, t4_options(save), t4_contest(save), t4_dex(save), t4_bag(save), t4_records(save), t4_poketch(save), method, 4, EVO_HEAP);
#else
            e->anim[0] = t4_evobegin(0, mon, species, t4_options(save), t4_contest(save), t4_dex(save), t4_bag(save), t4_records(save), method, 4, EVO_HEAP);
#endif
            e->state = EVO_WAIT;
            return 0;
        }
    } else if (e->state == EVO_WAIT) {
        if (!t4_evodone(e->anim[0]))
            return 0;
        t4_evofree(e->anim[0]);
        t4_heapdestroy(EVO_HEAP);
        e->state = 4;
    }
    return t4_orig(task);
}

typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;

#ifdef DIAG
#define D(i, v) (((volatile u32 *)DIAG_AT)[i] = (v))
#define DADD(id) do { volatile u32 *q = (volatile u32 *)DIAG_AT; q[2]++; if (!q[4]) q[4] = (id); } while (0)
#else
#define D(i, v) ((void)0)
#define DADD(id) ((void)0)
#endif
#define F(addr, ret, ...) ((ret (*)(__VA_ARGS__))((addr) | 1))
#ifndef FS_THUMB
#define FS_THUMB 1
#endif
#define FS(addr, ret, ...) ((ret (*)(__VA_ARGS__))((addr) | FS_THUMB))


static const char path[] = "is2l/pcevents.bin";

static void *scan(void *save, u32 *slot, u8 *gift)
{
    for (u32 i = 0; i < 12; i++) {
        if (F(A_GETCARD, void *, void *, u32, void *)(save, i, gift)) {
            *slot = i;
            return gift;
        }
    }
    return 0;
}

void *is2l_find(void *save, u32 *slot, u8 *gift)
{
    D(0, ((volatile u32 *)DIAG_AT)[0] + 1);
    void *r = scan(save, slot, gift);
    D(1, (u32)r);
    if (r)
        return r;
    if (!F(A_HASFREE, int, void *)(save))
        return 0;
    u32 file[0x18];
    FS(A_FSINIT, void, void *)(file);
    if (!FS(A_FSOPEN, int, void *, const char *)(file, path))
        return 0;
    u32 n = 0;
    FS(A_FSREAD, int, void *, void *, u32)(file, &n, 4);
    D(3, n);
    if (n && n < 0x800) {
        u32 start = F(A_RAND, u32, u32)(n);
        for (u32 k = 0; k < n; k++) {
            u32 i = start + k;
            if (i >= n)
                i -= n;
            FS(A_FSSEEK, int, void *, u32, u32)(file, 4 + i * 0xCC, 0);
            if (FS(A_FSREAD, int, void *, void *, u32)(file, gift, 0xCC) != 0xCC)
                break;
            u32 id = gift[0xB0] | (gift[0xB1] << 8);
            if (gift[0xB3] != 1 || id >= 0x800)
                continue;
            if (F(A_ISID, int, void *, u32)(save, id))
                continue;
            gift[0xB4] &= ~2;
            if (F(A_ADDCARD, int, void *, const void *)(save, gift)) {
                F(A_SETID, void, void *, u32)(save, id);
                DADD(id);
            }
            break;
        }
    }
    FS(A_FSCLOSE, int, void *)(file);
    return scan(save, slot, gift);
}

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef unsigned long long u64;
static u16 le16(const u8 *p) { return (u16)(p[0] | (p[1] << 8)); }
static u32 le32(const u8 *p) { return (u32)p[0] | ((u32)p[1] << 8) | ((u32)p[2] << 16) | ((u32)p[3] << 24); }
static void w16(u8 *p, u32 v) { p[0] = (u8)v; p[1] = (u8)(v >> 8); }
static void w32(u8 *p, u32 v) { p[0] = (u8)v; p[1] = (u8)(v >> 8); p[2] = (u8)(v >> 16); p[3] = (u8)(v >> 24); }
static const u8 ev_perm[] = {0,1,2,3, 0,1,3,2, 0,2,1,3, 0,3,1,2, 0,2,3,1, 0,3,2,1, 1,0,2,3, 1,0,3,2,
    2,0,1,3, 3,0,1,2, 2,0,3,1, 3,0,2,1, 1,2,0,3, 1,3,0,2, 2,1,0,3, 3,1,0,2,
    2,3,0,1, 3,2,0,1, 1,2,3,0, 1,3,2,0, 2,1,3,0, 3,1,2,0, 2,3,1,0, 3,2,1,0,
    0,1,2,3, 0,1,3,2, 0,2,1,3, 0,3,1,2, 0,2,3,1, 0,3,2,1, 1,0,2,3, 1,0,3,2};
static const u8 ev_inv[] = {0,1,2,4,3,5,6,7,12,18,13,19,8,10,14,20,16,22,9,11,15,21,17,23,0,1,2,4,3,5,6,7};
#define EV_HOST 1
#include "../src/hooks_swsh_ev.h"
static int hex(const char *s, u8 *o, int n) { int i; unsigned v; for (i = 0; i < n; i++) { if (sscanf(s + 2 * i, "%2x", &v) != 1) return 0; o[i] = (u8)v; } return 1; }
int main(int argc, char **argv) {
    FILE *f = fopen(argv[1], "rb"), *v = fopen(argv[2], "r");
    static u8 tab[1 << 20];
    static char nm[64], ex[1024];
    size_t sz = fread(tab, 1, sizeof tab, f);
    u32 n = le32(tab + 8), k, id32, g, lang, ec, pid, ok = 0, bad = 0;
    (void)argc; (void)sz;
    while (fscanf(v, "%u %63s %u %u %u %u %u %1023s", &k, nm, &id32, &g, &lang, &ec, &pid, ex) == 8) {
        u8 name[26], want[EV_PK], pk[EV_PK], enc[EV_PK];
        hex(nm, name, 26); hex(ex, want, EV_PK);
        ev_build(tab + 16 + EV_REC * k, pk, name, id32, g, lang, ec, pid);
        ev_encrypt(pk, enc);
        if (!memcmp(enc, want, EV_PK) && ev_slot_species(enc) == le16(tab + 16 + EV_REC * k + 2)) ok++; else { bad++; printf("MISMATCH %u\n", k); }
    }
    {
        u8 z[EV_PK] = {0}, e[EV_PK];
        ev_encrypt(z, e);
        if (ev_slot_species(e) != 0 || ev_slot_species(z) != 0) { bad++; printf("EMPTY FAIL\n"); }
    }
    printf("records %u vectors ok %u bad %u\n", n, ok, bad);
    return bad != 0;
}

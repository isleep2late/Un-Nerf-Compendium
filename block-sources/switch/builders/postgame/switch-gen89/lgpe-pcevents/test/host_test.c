#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned int u32; typedef unsigned long long u64;
static u16 le16(const u8 *p) { return (u16)(p[0] | (p[1] << 8)); }
static u32 le32(const u8 *p) { return (u32)p[0] | ((u32)p[1] << 8) | ((u32)p[2] << 16) | ((u32)p[3] << 24); }
static void w16(u8 *p, u32 v) { p[0] = (u8)v; p[1] = (u8)(v >> 8); }
static void w32(u8 *p, u32 v) { p[0] = (u8)v; p[1] = (u8)(v >> 8); p[2] = (u8)(v >> 16); p[3] = (u8)(v >> 24); }
#define EV_HOST 1
#include "../src/hooks_lgpe_ev.h"
static void hex(const char *s, u8 *o, int n) { for (int i = 0; i < n; i++) sscanf(s + 2 * i, "%2hhx", &o[i]); }
int main(int c, char **v) {
    FILE *f = fopen(v[1], "rb"); static u8 tab[1 << 16]; size_t tn = fread(tab, 1, sizeof tab, f); fclose(f);
    u32 n = le32(tab + 8); if (memcmp(tab, "IS2LWB7", 7) || 16 + n * EV_REC != tn) { puts("bad table"); return 1; }
    FILE *g = fopen(v[2], "r"); char line[4096]; int ok = 0, bad = 0;
    while (fgets(line, sizeof line, g)) {
        u32 k, id, gen; char nm[64], ench[1024];
        if (sscanf(line, "%u %63s %u %u %1023s", &k, nm, &id, &gen, ench) != 5) continue;
        u8 name[26], want[EV_PK], pk[EV_PK], enc[EV_PK], back[EV_PK];
        hex(nm, name, 26); hex(ench, want, EV_PK);
        ev_build(tab + 16 + EV_REC * k, pk, name, id, gen);
        ev_encrypt(pk, enc);
        int r = ev_decrypt(enc, back);
        if (!memcmp(enc, want, EV_PK) && r && !memcmp(back, pk, EV_PK)) ok++; else { bad++; printf("mismatch %u\n", k); }
    }
    printf("%s: %d ok %d bad of %u events\n", v[2], ok, bad, n);
    return bad != 0;
}

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned int u32; typedef unsigned long long u64;
#include "pcev_core.h"
int main(int argc, char **argv) {
    if (argc < 9) return 2;
    FILE *f = fopen(argv[1], "rb"); static u8 tab[1 << 20]; size_t tn = fread(tab, 1, sizeof tab, f); fclose(f);
    u32 version = atoi(argv[3]), use_box_me = atoi(argv[8]);
    static u8 mem[PE_SLOT * (PE_NSLOT + 8)];
    u8 *box = mem + PE_SLOT * 4;
    u8 blank[PE_SLOT]; memset(blank, 0, sizeof blank); pe_encrypt(blank);
    for (u32 s = 0; s < PE_NSLOT; s++) memcpy(box + PE_SLOT * s, blank, PE_SLOT);
    memset(mem, 0xA5, PE_SLOT * 4);
    u8 ms[0x60]; memset(ms, 0, sizeof ms);
    pe_w16(ms, atoi(argv[5])); pe_w16(ms + 2, atoi(argv[6])); ms[4] = version; ms[5] = atoi(argv[7]); ms[7] = 2;
    for (u32 i = 0; argv[4][i] && i < 12; i++) ms[0x10 + 2 * i] = argv[4][i];
    PeMe me; PeState ps; memset(&ps, 0, sizeof ps); memset(&me, 0, sizeof me);
    if (!pe_me_from_status(ms, version, &me)) { puts("mystatus rejected"); return 1; }
    u64 nx; u8 *found = pe_box_from_hit(box + PE_SLOT * 500, (u64)mem, (u64)mem + sizeof mem, &nx);
    if (found != box) { puts("box_from_hit failed"); return 1; }
    u32 n = 0, r, seed = 12345;
    if (pe_query(&ps, tab, box) != PE_READY) { puts("query not ready"); return 1; }
    while ((r = pe_deliver(&ps, tab, box, &me, seed)) < PE_ACK) {
        n++; seed = seed * 1103515245u + 12345u;
        if (use_box_me && n == 1) { PeMe m2; memset(&m2, 0, sizeof m2);
            if (pe_me_from_box(box, version, &m2)) { if (m2.tid != me.tid || m2.sid != me.sid || memcmp(m2.name, me.name, 26) || m2.gender != me.gender) { puts("me_from_box mismatch"); return 1; } puts("me_from_box ok"); } else puts("me_from_box: first card not player OT"); }
        if (n == 3) memset(&ps, 0, sizeof ps);
    }
    printf("delivered %u end %x table %zu query %x box_ok %d\n", n, r, tn, pe_query(&ps, tab, box), pe_box_ok(box));
    f = fopen(argv[2], "wb"); fwrite(box, 1, PE_SLOT * PE_NSLOT, f); fclose(f);
    return 0;
}

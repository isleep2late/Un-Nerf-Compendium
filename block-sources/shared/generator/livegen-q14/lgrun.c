/* lgrun.c - host runner for the tests (not shipped). Reads a table blob and runs lg_generate for a range of seeds.
 * usage: lgrun <table.lgt> <mode> <theme_gid|255> <partner_gid|255> <size> <flags> <level> <seed0> <count>
 * writes, per seed, 1 byte member count + LG_OUT_SIZE bytes to stdout. Seed i = seed0 + i (seed passed in the request). */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "livegen.h"

int main(int argc, char **argv) {
    static unsigned char tab[65536];
    unsigned char req[LG_REQ_SIZE], out[LG_OUT_SIZE + 1];
    FILE *f;
    unsigned long seed0, count, i;
    if (argc < 10) { fprintf(stderr, "usage\n"); return 2; }
    f = fopen(argv[1], "rb");
    if (!f) return 2;
    fread(tab, 1, sizeof tab, f);
    fclose(f);
    memset(req, 0, sizeof req);
    req[LG_RQ_MODE] = (unsigned char)atoi(argv[2]);
    req[LG_RQ_THEME] = (unsigned char)atoi(argv[3]);
    req[LG_RQ_PARTNER] = (unsigned char)atoi(argv[4]);
    req[LG_RQ_SIZE] = (unsigned char)atoi(argv[5]);
    req[LG_RQ_FLAGS] = (unsigned char)atoi(argv[6]);
    req[LG_RQ_LEVEL] = (unsigned char)atoi(argv[7]);
    seed0 = strtoul(argv[8], 0, 0);
    count = strtoul(argv[9], 0, 0);
    for (i = 0; i < count; i++) {
        unsigned long s = (seed0 + i) & 0xFFFFFFFFul;
        int n;
        req[LG_RQ_SEED] = (unsigned char)s; req[LG_RQ_SEED + 1] = (unsigned char)(s >> 8);
        req[LG_RQ_SEED + 2] = (unsigned char)(s >> 16); req[LG_RQ_SEED + 3] = (unsigned char)(s >> 24);
        memset(out, 0xEE, sizeof out);
        n = lg_generate(tab, req, out + 1, 0, 0);
        out[0] = (unsigned char)(n < 0 ? 0xF0 + (n & 15) : n);
        fwrite(out, 1, LG_OUT_SIZE + 1, stdout);
    }
    return 0;
}

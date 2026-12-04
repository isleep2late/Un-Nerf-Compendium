/* UNTESTED DRAFT (lane K3). Host reference for the unicorn harness: runs livegen.c (the shared core, read only) on a
 * table file and raw 36-byte requests read from stdin (hex lines); writes per request one byte count + 240 bytes. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "livegen.h"
int main(int argc, char **argv) {
    static unsigned char tab[65536];
    unsigned char req[LG_REQ_SIZE], out[LG_OUT_SIZE + 1];
    char line[256];
    FILE *f = fopen(argv[1], "rb");
    if (!f || argc < 2) return 2;
    if (fread(tab, 1, sizeof tab, f) == 0) return 2;
    fclose(f);
    while (fgets(line, sizeof line, stdin)) {
        int i, n;
        for (i = 0; i < LG_REQ_SIZE; i++) { unsigned v; sscanf(line + 2 * i, "%2x", &v); req[i] = (unsigned char)v; }
        memset(out, 0xEE, sizeof out);
        n = lg_generate(tab, req, out + 1, 0, 0);
        out[0] = (unsigned char)(n < 0 ? 0xF0 + (n & 15) : n);
        fwrite(out, 1, sizeof out, stdout);
    }
    return 0;
}

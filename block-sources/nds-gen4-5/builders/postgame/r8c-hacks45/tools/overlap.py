import sys, ndspy.rom, ndspy.narc
def narc(p, path):
    r = ndspy.rom.NintendoDSRom.fromFile(p); return ndspy.narc.NARC(r.getFileByName(path)).files
path = sys.argv[1]; R, H, P = [narc(p, path) for p in sys.argv[2:5]]
pg = [i for i in range(len(R)) if P[i] != R[i]]
same = [i for i in pg if H[i] == R[i]]; diff = [i for i in pg if H[i] != R[i]]
print('postgame-changed', len(pg), 'hack-retail', len(same), 'hack-changed', len(diff))
print('hack-changed:', diff)

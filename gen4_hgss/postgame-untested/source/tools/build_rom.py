#!/usr/bin/env python3
# Puts the assembled post-game scripts into the Un-Nerf HeartGold/SoulSilver ROMs (a/0/1/2 = scr_seq.narc).
import hashlib, os, re, subprocess, sys
import ndspy.rom, ndspy.narc

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN = "/path/to/AI/Games/Pokemon/Pokemon ROMs/Clean"
GAMES = [("heartgold", "Pokemon - HeartGold Version (USA).nds", "93f950590eff7bb492c10853d87998b1d668399e"),
         ("soulsilver", "Pokemon - SoulSilver Version (USA).nds", "587ecbb100f4e92528d3aa6e3a4b2f4ac7ded8f0")]
B = os.path.join(HERE, "build")


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def main():
    names = [l.strip() for l in open(os.path.join(B, "changed_scripts.txt")) if l.strip()]
    members = {}
    for n in names:
        m = re.match(r"scr_seq_(\d{4})", n)
        idx = int(m.group(1))
        new = open(os.path.join(B, "scr", n[:-2] + ".bin"), "rb").read()
        old = open(os.path.join(B, "scr_pristine", n[:-2] + ".bin"), "rb").read()
        members[idx] = (n, old, new)
    for game, fname, unnerf_sha in GAMES:
        src = os.path.join(CLEAN, fname)
        base = os.path.join(B, "%s-unnerf-base.nds" % game)
        subprocess.check_call([sys.executable, os.path.join(HERE, "unnerf-base", "hgss_unnerf.py"), src, "--out", base])
        data = open(base, "rb").read()
        if sha1(data) != unnerf_sha:
            print("%s: Un-Nerf base SHA-1 %s differs from the published %s (continuing; ndspy version?)" % (game, sha1(data), unnerf_sha))
        rom = ndspy.rom.NintendoDSRom(data)
        fid = rom.filenames.idOf("a/0/1/2")
        narc = ndspy.narc.NARC(rom.files[fid])
        if len(narc.files) != 965:
            raise SystemExit("%s: a/0/1/2 has %d members, expected 965" % (game, len(narc.files)))
        for idx, (n, old, new) in sorted(members.items()):
            if narc.files[idx] != old:
                raise SystemExit("%s: member %d is not the pristine %s; nothing written" % (game, idx, n))
            narc.files[idx] = new
        rom.files[fid] = narc.save()
        out = os.path.join(HERE, "out", "%s-unnerf-postgame-UNTESTED.nds" % game)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        blob = rom.save()
        check = ndspy.rom.NintendoDSRom(blob)
        cn = ndspy.narc.NARC(check.files[check.filenames.idOf("a/0/1/2")])
        for idx, (n, old, new) in members.items():
            if cn.files[idx] != new:
                raise SystemExit("%s: read-back of member %d failed" % (game, idx))
        if check.arm9 != rom.arm9 or bytes(check.arm9) != bytes(ndspy.rom.NintendoDSRom(data).arm9):
            raise SystemExit("%s: ARM9 changed on save" % game)
        open(out, "wb").write(blob)
        os.remove(base)
        print("%s: %d script members replaced; output %s size %d sha1 %s" % (game, len(members), out, len(blob), sha1(blob)))


if __name__ == "__main__":
    main()

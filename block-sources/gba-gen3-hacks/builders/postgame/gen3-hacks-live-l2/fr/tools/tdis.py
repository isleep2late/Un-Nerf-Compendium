"""thumb disassembly of a ROM slice with objdump (addresses as GBA addresses)."""
import os, subprocess, sys, tempfile
def dis(rom, off, n):
    with tempfile.NamedTemporaryFile(delete=False, dir=os.environ.get("TMPDIR", "/tmp")) as f:
        f.write(bytes(rom[off:off + n])); p = f.name
    out = subprocess.run(["arm-none-eabi-objdump", "-D", "-b", "binary", "-m", "arm", "-M", "force-thumb",
                          "--adjust-vma=0x%X" % (0x08000000 + off), p], capture_output=True, text=True).stdout
    os.unlink(p)
    return "\n".join(l for l in out.splitlines() if ":\t" in l)
if __name__ == "__main__":
    rom = open(sys.argv[1], "rb").read()
    print(dis(rom, int(sys.argv[2], 16) & ~1, int(sys.argv[3], 16)))

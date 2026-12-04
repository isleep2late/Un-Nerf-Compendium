import subprocess, sys, os, tempfile
def dis(rom, off, n, path_hint=None):
    """objdump Thumb disassembly of rom[off:off+n] at GBA address."""
    d = tempfile.mkdtemp(dir=os.environ.get("TMPDIR", "/tmp"))
    p = os.path.join(d, "seg.bin")
    open(p, "wb").write(rom[off:off + n])
    out = subprocess.run(["arm-none-eabi-objdump", "-D", "-b", "binary", "-m", "arm", "-M", "force-thumb",
                          "--adjust-vma=0x%X" % (0x08000000 + off), p], capture_output=True, text=True).stdout
    os.remove(p); os.rmdir(d)
    return "\n".join(l for l in out.splitlines() if l.startswith(" "))
if __name__ == "__main__":
    rom = open(sys.argv[1], "rb").read()
    print(dis(rom, int(sys.argv[2], 16), int(sys.argv[3], 16)))

import sys, os, subprocess, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ptmap import *
rom = open(sys.argv[1], 'rb').read()
xm = load_xmap(sys.argv[2], rom)
for name in sys.argv[3:]:
    reg, addr, b = func_bytes(rom, xm, name)
    with tempfile.NamedTemporaryFile(suffix='.bin', delete=False) as t:
        t.write(b)
    out = subprocess.run(['arm-none-eabi-objdump', '-D', '-b', 'binary', '-marm', '-M', 'force-thumb', '--adjust-vma=0x%x' % addr, t.name], capture_output=True, text=True).stdout
    os.unlink(t.name)
    print('=====', name, reg, hex(addr), len(b))
    print('\n'.join(l for l in out.split('\n') if l.startswith(' ')))

import subprocess, re, struct
MC = '/usr/lib/llvm-18/bin/llvm-mc'
def asm(text):
    import tempfile, os
    with tempfile.TemporaryDirectory() as d:
        o = os.path.join(d, 'a.o'); bn = os.path.join(d, 'a.bin')
        r = subprocess.run([MC, '-triple=aarch64', '-filetype=obj', '-o', o], input=text, capture_output=True, text=True)
        if r.returncode or 'error' in r.stderr:
            raise SystemExit('asm error: ' + r.stderr + '\n' + text)
        subprocess.run(['/usr/lib/llvm-18/bin/llvm-objcopy', '-O', 'binary', '--only-section=.text', o, bn], check=True)
        return open(bn, 'rb').read()
CONDS = {'eq':0,'ne':1,'hs':2,'cs':2,'lo':3,'cc':3,'mi':4,'pl':5,'vs':6,'vc':7,'hi':8,'ls':9,'ge':10,'lt':11,'gt':12,'le':13,'al':14}
def b(src, dst, link=False):
    off = (dst - src) >> 2
    assert -(1 << 25) <= off < (1 << 25)
    return struct.pack('<I', (0x94000000 if link else 0x14000000) | (off & 0x3FFFFFF))
def bcond(src, dst, cond):
    off = (dst - src) >> 2
    assert -(1 << 18) <= off < (1 << 18)
    return struct.pack('<I', 0x54000000 | ((off & 0x7FFFF) << 5) | CONDS[cond])
def ins(src, text):
    m = re.fullmatch(r'\s*b\.(\w+)\s+@(0x[0-9a-fA-F]+)\s*', text)
    if m: return bcond(src, int(m.group(2), 16), m.group(1))
    m = re.fullmatch(r'\s*(bl|b)\s+@(0x[0-9a-fA-F]+)\s*', text)
    if m: return b(src, int(m.group(2), 16), m.group(1) == 'bl')
    return asm(text)

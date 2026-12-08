import sys
sys.path.insert(0, __import__('os').path.dirname(__file__))
from ndsfs import *
d = open(sys.argv[1], 'rb').read()
a, mp = arm9_plain(d)
open(sys.argv[2], 'wb').write(a)
print(header(d)['code'], hex(header(d)['arm9_ram']), len(a), hex(mp))

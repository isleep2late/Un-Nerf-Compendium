import sys, re
pat = re.compile(bytes.fromhex(sys.argv[1]).replace(b"\xee", b".") if False else sys.argv[1].encode())

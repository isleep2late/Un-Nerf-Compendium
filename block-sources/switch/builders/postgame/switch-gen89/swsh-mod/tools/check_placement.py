import json
import sys

before = json.load(open(sys.argv[1]))
after = json.load(open(sys.argv[2]))
spec = json.load(open(sys.argv[3]))
name = spec['list']
added = after[name][len(before[name]):]
kept = dict(after)
kept[name] = after[name][:len(before[name])]
if kept != before:
    sys.exit('retail zone content changed')
if len(added) != len(spec['add']):
    sys.exit('added count')


def strip(o):
    if isinstance(o, dict):
        return {k: strip(v) for k, v in o.items() if k != 'Location3f'}
    if isinstance(o, list):
        return [strip(v) for v in o]
    return o


if strip(added) != strip(spec['add']):
    sys.exit('added object differs from the spec')
ident = added[0]['Field00']['Field00']
print('zone check OK: %s %d -> %d, new object at %s talk key 0x%016X' % (name, len(before[name]), len(after[name]), ident['Location3f'], ident['Hash11']))

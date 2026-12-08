GAMES = {
    'b2us': dict(code='IREO', ov=33, find=0x021783f8, hook=0x0217c660, party=0x0221E424),
    'w2us': dict(code='IRDO', ov=33, find=0x02178438, hook=0x0217c6a0, party=0x0221E464),
}
for g in GAMES.values():
    g['diag'] = g['hook'] + 0x1c0

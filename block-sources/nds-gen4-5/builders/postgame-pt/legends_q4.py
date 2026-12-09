#!/usr/bin/env python3
import os
import sys

tree = os.path.abspath(sys.argv[1])
RUINS = (('rock_peak_ruins', 'RockPeakRuins', 'VAR_ROCK_PEAK_RUINS_STATE'),
         ('iceberg_ruins', 'IcebergRuins', 'VAR_ICEBERG_RUINS_STATE'),
         ('iron_ruins', 'IronRuins', 'VAR_IRON_RUINS_STATE'))
log = []
for m, lab, var in RUINS:
    p = os.path.join(tree, 'res/field/maps', m, 'scripts.s')
    s = open(p, encoding='utf-8').read()
    old = '%s_OnTransition:\n    GoToIfLt %s, RUINS_STATE_DID_NOT_CATCH_REGI, %s_ResetState\n' % (lab, var, lab)
    new = ('%s_OnTransition:\n    GoToIfEq %s, RUINS_STATE_DID_NOT_CATCH_REGI, %s_ResetState\n'
           '    GoToIfLt %s, RUINS_STATE_DID_NOT_CATCH_REGI, %s_ResetState\n') % (lab, var, lab, var, lab)
    if new in s:
        continue
    if s.count(old) != 1:
        raise SystemExit('%s: OnTransition not as expected' % m)
    open(p, 'w', encoding='utf-8').write(s.replace(old, new))
    log.append('%s: a Regi that was defeated or fled from is reset with the ruins on the next entry' % m)
print('\n'.join(log) if log else 'already applied')

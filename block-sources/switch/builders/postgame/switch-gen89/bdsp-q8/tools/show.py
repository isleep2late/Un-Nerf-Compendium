import sys; sys.path.insert(0,'/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89/bdsp-q8/tools')
import evpatch
b=evpatch.Bundle(sys.argv[1])
for spec in sys.argv[2:]:
    scr, lab = spec.split(':')
    s=b.script(scr)
    for l in s.labels():
        if l==lab or (lab.endswith('*') and l.startswith(lab[:-1])):
            print(l+':'); [print('  '+x) for x in s.listing(l)]

import hashlib
import importlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from swshamx import Amx, WORK

TITLES = {'sword': '0100ABF008968000', 'shield': '01008DB008C2C000'}
PATCHES = [p for p in sys.argv[1:]] or ['p_starters']

def main():
    report = {}
    for ver, tid in TITLES.items():
        src_dir = os.path.join(WORK, 'extract', ver, 'romfs', 'bin', 'script', 'amx')
        out_root = os.path.join(WORK, 'swsh-mod', os.environ.get('SWSH_OUT', 'out'), ver, tid)
        notes = []
        files = {}
        for name in PATCHES:
            mod = importlib.import_module(name)
            src = os.path.join(src_dir, mod.SCRIPT + '.amx')
            amx = Amx(src)
            if hasattr(mod, 'version_apply'):
                notes += mod.version_apply(amx, ver)
            else:
                notes += mod.apply(amx)
            rel = os.path.join('romfs', 'bin', 'script', 'amx', mod.SCRIPT + '.amx')
            sha = amx.write(os.path.join(out_root, rel))
            files[rel] = {'sha1': sha, 'source_sha1': hashlib.sha1(amx.orig).hexdigest(),
                          'code_added': len(amx.code) - amx.orig_code_len, 'data_added': len(amx.data) - amx.orig_data_len,
                          'natives': len(amx.natives)}
        report[ver] = {'title_id': tid, 'files': files, 'notes': notes}
    print(json.dumps(report, indent=1))

if __name__ == '__main__':
    main()

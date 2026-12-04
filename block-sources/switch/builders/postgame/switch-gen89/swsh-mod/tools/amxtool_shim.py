import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools', 'scripts'))
import amxtool

def ops():
    return amxtool.load_opcodes()

"""make.py runs without numpy: this only tells when rods must be built again (the kit or the maps changed)"""
import hashlib,os
def version(parts):
    d=os.path.dirname(os.path.abspath(__file__));h=hashlib.md5()
    for f in('rods.py','balloon.py','beads.py'):
        with open(os.path.join(d,f),'rb') as o: h.update(o.read())
    h.update(str(os.path.getmtime(parts)).encode());return h.hexdigest()

import odb, sys, os
from openroad import Design, Tech
src, dst_odb, dst_def = sys.argv[1], sys.argv[2], sys.argv[3]
db = odb.dbDatabase.create()
odb.read_db(db, src)
blk = db.getChip().getBlock(); tech = db.getTech()
U = blk.getDbUnitsPerMicron()
u = lambda v: int(round(v*U))
L = {n: tech.findLayer(n) for n in ['Metal2','Metal3','Metal4','Metal5']}
V = {n: tech.findVia(n) for n in ['Via2_HH','Via3_HH','Via4_HH']}
def rect(x1,y1,x2,y2): return odb.Rect(u(x1),u(y1),u(x2),u(y2))
# overlap check against existing wiring (non-power nets) on the layers we use
plan = {
 'VSS': [('Metal2',0,6.36,5,78.64),('Metal3',2.5,30.91,4.5,32.51),('Metal4',2.5,30.91,4.5,32.51),('Metal5',2.5,30.91,10.5,32.51)],
 'VDD': [('Metal2',1031.36,1104,1103.64,1110),('Metal3',1101.2,1104.5,1102.8,1106.5),('Metal4',1101.2,946.69,1102.8,1106.5),('Metal5',1099.0,946.69,1102.8,948.29)],
}
stacks = {'VSS': [(2.5,30.91,4.5,32.51,['Via2_HH','Via3_HH','Via4_HH'])],
          'VDD': [(1101.2,1104.5,1102.8,1106.5,['Via2_HH','Via3_HH']),(1101.2,946.69,1102.8,948.29,['Via4_HH'])]}
conf = []
for net in blk.getNets():
    if net.getName() in ('VDD','VSS'): continue
    w = net.getWire()
    if not w: continue
    for b in odb.getWireShapes(w) if hasattr(odb,'getWireShapes') else []:
        pass
# generic check using dbWireDecoder
def wire_boxes(net):
    w = net.getWire(); out=[]
    if not w: return out
    dec = odb.dbWireDecoder(); dec.begin(w)
    import itertools
    while True:
        op = dec.next()
        if op == odb.dbWireDecoder.END_DECODE: break
        if op in (odb.dbWireDecoder.SEGMENT, odb.dbWireDecoder.RECT, odb.dbWireDecoder.VIA, odb.dbWireDecoder.TECH_VIA, odb.dbWireDecoder.POINT):
            pass
    return out
# simpler: use OpenROAD shapes via block.getNets() bounding by dbWire.getBBox per layer is not exposed; use wire geometry via odb.dbWire.getShapes if available
for net in blk.getNets():
    if net.getName() in ('VDD','VSS'): continue
    w = net.getWire()
    if not w: continue
    try: shapes = w.getShapes()
    except Exception: shapes = []
    for s in shapes:
        lyr = s.getTechLayer().getName() if s.isVia()==False else None
        if lyr is None: continue
        bb = s.getBox()
        for pn,items in plan.items():
            for (ln,x1,y1,x2,y2) in items:
                if ln==lyr and bb.intersects(rect(x1-0.3,y1-0.3,x2+0.3,y2+0.3)):
                    conf.append((net.getName(),ln,bb.xMin()/U,bb.yMin()/U,bb.xMax()/U,bb.yMax()/U))
print('CONFLICTS', len(conf), conf[:10])
if conf and os.environ.get('FORCE')!='1': sys.exit(2)
for pn,items in plan.items():
    net = blk.findNet(pn)
    sw = odb.dbSWire_create(net, 'ROUTED')
    for (ln,x1,y1,x2,y2) in items:
        odb.dbSBox_create(sw, L[ln], u(x1),u(y1),u(x2),u(y2), 'STRIPE')
    for (x1,y1,x2,y2,vias) in stacks[pn]:
        p=0.66; nx=int((x2-x1-0.5)//p)+1; ny=int((y2-y1-0.5)//p)+1
        ox=(x1+x2)/2-(nx-1)*p/2; oy=(y1+y2)/2-(ny-1)*p/2
        for vn in vias:
            for i in range(nx):
                for j in range(ny):
                    odb.dbSBox_create(sw, V[vn], u(ox+i*p), u(oy+j*p), 'STRIPE')
odb.write_db(db, dst_odb)
odb.write_def(blk, dst_def)
print('WROTE')

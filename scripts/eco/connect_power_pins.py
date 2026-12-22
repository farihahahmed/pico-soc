# Run on the odb right after Odb.ApplyDEFTemplate (before placement) so routing avoids the straps.
# Connect A45_A def-template power pins (Metal2 at die edge) to the core power ring.
import odb, sys
src, dst_odb, dst_def = sys.argv[1], sys.argv[2], sys.argv[3]
db = odb.dbDatabase.create(); odb.read_db(db, src)
blk = db.getChip().getBlock(); tech = db.getTech(); U = blk.getDbUnitsPerMicron()
u = lambda v: int(round(v*U))
L = {n: tech.findLayer(n) for n in ['Metal2','Metal3','Metal4','Metal5']}
V = {n: tech.findVia(n) for n in ['Via2_HH','Via3_HH','Via4_HH']}
plan = {
 # VSS: 6 template pins at left edge (x 0-1, y 6.36-78.64) -> outer ring left side (Metal4, x 1.88-4.38)
 'VSS': dict(rects=[('Metal2',0,6.36,4.38,78.64),('Metal3',1.88,6.36,4.38,78.64)],
             vias=[(1.88,6.36,4.38,78.64,['Via2_HH','Via3_HH'])]),
 # VDD: 6 template pins at top edge (x 1031.36-1103.64, y 1109-1110) -> inner ring top side (Metal5, y 1099.1-1101.6)
 'VDD': dict(rects=[('Metal2',1031.36,1099.1,1100.5,1110),('Metal2',1100.0,1101.0,1103.64,1110),('Metal3',1031.36,1099.1,1100.5,1101.6),('Metal4',1031.36,1099.1,1100.5,1101.6)],
             vias=[(1031.36,1099.1,1100.5,1101.6,['Via2_HH','Via3_HH','Via4_HH'])]),
}
P = 0.66; M = 0.45
for netname, p in plan.items():
    sw = odb.dbSWire_create(blk.findNet(netname), 'ROUTED')
    for (ln,x1,y1,x2,y2) in p['rects']:
        odb.dbSBox_create(sw, L[ln], u(x1),u(y1),u(x2),u(y2), 'STRIPE')
    n = 0
    for (x1,y1,x2,y2,vias) in p['vias']:
        nx = int((x2-x1-2*M)//P)+1; ny = int((y2-y1-2*M)//P)+1
        ox = (x1+x2)/2-(nx-1)*P/2; oy = (y1+y2)/2-(ny-1)*P/2
        for vn in vias:
            for i in range(nx):
                for j in range(ny):
                    odb.dbSBox_create(sw, V[vn], u(ox+i*P), u(oy+j*P), 'STRIPE'); n += 1
    print(netname, 'vias', n)
odb.write_db(db, dst_odb); odb.write_def(blk, dst_def); print('WROTE')

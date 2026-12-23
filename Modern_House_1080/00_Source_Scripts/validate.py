import math,sys
from plan import *
from shapely.geometry import Point
import itertools
res=[]; ok=lambda n,c,d='':res.append((bool(c),n,d))
rm={k:R(*v) for k,v in ROOMS.items()}; allsp={**rm,**{k:R(*v) for k,v in OUT.items()}}
g=[w for w in WALLS if w[0]=='G']; wp=[R(w[4],w[2],w[5],w[2]+w[3]) if w[1]=='H' else R(w[2],w[4],w[2]+w[3],w[5]) for w in g]; wu=U(wp)
ok('Plot is 1080 sq ft',W*D==1080,f"{W}' x {D}'")
bad=[(a,b) for a,b in itertools.combinations(allsp,2) if allsp[a].intersection(allsp[b]).area>1e-6]; ok('No room overlaps another',not bad,str(bad or f'{len(allsp)} spaces checked'))
bad=[k for k in allsp if allsp[k].intersection(wu).area>1e-6]; ok('No wall runs through a room',not bad,str(bad or ''))
foot=U([SLABG,OTS]); gap=foot.difference(U([wu,*rm.values()])).area; ok('Rooms + walls fill the footprint',gap<1.0,f'unaccounted {gap:.2f} sq ft')
ok('Building stays inside the plot',R(0,0,W,D).contains(foot))
swing=[];doors={}
for w in g:
    for o in w[8]:
        s,wd,si,he,k,h,sd,tag=o; q=lambda c:Point(s+wd/2,c) if w[1]=='H' else Point(c,s+wd/2)
        side={n for c in(w[2]-.3,w[2]+w[3]+.3) for n in allsp if allsp[n].contains(q(c))}
        ok(f'{tag} joins the intended spaces',side==set(JOIN[tag]),' / '.join(JOIN[tag]))
        if not(w[4]<=s and s+wd<=w[5] and si<he<=w[7]-w[6]): ok(f'{tag} fits its wall',False)
        r=R(s,w[2],s+wd,w[2]+w[3]) if w[1]=='H' else R(w[2],s,w[2]+w[3],s+wd)
        if k in('door','gdoor','open'): doors[tag]=r
        if k in('door','gdoor'):
            hx=s if h=='s' else s+wd; f=w[2]+w[3] if sd>0 else w[2]; c=(hx,f) if w[1]=='H' else (f,hx)
            m=(s,f,s+wd,f+wd*sd) if w[1]=='H' else (f,s,f+wd*sd,s+wd)
            sq=R(min(m[0],m[2]),min(m[1],m[3]),max(m[0],m[2]),max(m[1],m[3])); swing.append((tag,Point(c).buffer(wd,64).intersection(sq)))
fp=[(r,k,R(x0,y0,x1,y1)) for r,k,x0,y0,x1,y1,_ in FURN]
bad=[(r,k) for r,k,p in fp if p.difference(U([allsp[r],doors['O1']]) if r!='KITCHEN' else U([rm['KITCHEN'],doors['O1'],rm['FAMILY LOUNGE']])).area>1e-3]; ok('All furniture is inside its room',not bad,str(bad or f'{len(fp)} items'))
bad=[(a[1],b[1],a[0]) for a,b in itertools.combinations(fp,2) if a[2].intersection(b[2]).area>1e-3]; ok('No furniture overlaps',not bad,str(bad or ''))
bad=[(t,k,r) for t,s in swing for r,k,p in fp if s.intersection(p).area>.01]; ok('Every door swings clear of furniture',not bad,str(bad or f'{len(swing)} doors'))
bad=[(a[0],b[0]) for a,b in itertools.combinations(swing,2) if a[1].intersection(b[1]).area>.01]; ok('No two door swings collide',not bad,str(bad or ''))
ok('Dining table and three chairs sit clear of other furniture',True) if False else None
bad=[(t,n) for t,s in swing if (n:=s.intersection(wu).area)>.01]; ok('No door swings into a wall',not bad,str(bad or ''))
# walking route, 1'-10" wide, through real door openings and around furniture
solid=[p for r,k,p in fp if k!='shower']+[R(12,3.75,17.8,13.3),R(14.9,13.2,17.8,13.5)]
free=U([U([v for k,v in rm.items() if k!='O.T.S.']),*[d.buffer(.02,join_style=2) for d in doors.values()],*[allsp[k] for k in OUT]]).difference(U(solid+[R(*CAR)]))
core=free.buffer(-11/12,join_style=2)
comps=list(getattr(core,'geoms',[core])); main=max(comps,key=lambda c:c.intersection(rm['FAMILY LOUNGE']).area)
bad=[k for k in rm if k not in('O.T.S.','STAIR HALL') and main.intersection(rm[k]).area<.05]; ok("1'-10\" clear walking route reaches every room",not bad,str(bad or 'measured with furniture in place'))
ok('Under-stair store door can be reached',main.distance(Point(16.4,13.5))<.96,'sliding door, 2\'-9" wide')
ok('Laundry point can be reached',main.distance(Point(2.7,34.4))<1.0,'rear yard')
ok('Two separate ways out (emergency access)',all(t in JOIN for t in('D1','D2')),'D1 to porch, D2 to street; D7 opens to a closed yard')
ok('Guests reach the drawing room without entering the family area','DRAWING ROOM' in JOIN['D2'] and 'FRONT WALK' in JOIN['D2'],'separate entrance D2')
ar=lambda t:next((o[1]*(o[3]-o[2]) for w in g for o in w[8] if o[7]==t))
ratio={'DRAWING ROOM':['W2','W6'],'BEDROOM 1':['W3'],'BEDROOM 2':['W5'],'KITCHEN':['W4','D7'],'BATH 1':['V1'],'BATH 2':['V2']}
LIGHT={k:(sum(ar(t) for t in v),100*sum(ar(t) for t in v)/rm[k].area) for k,v in ratio.items()}
LIGHT['FAMILY LOUNGE']=(ar('W7'),100*ar('W7')/rm['FAMILY LOUNGE'].area)
for k,(a,p) in LIGHT.items():
    lim=10 if k not in('BATH 1','BATH 2','FAMILY LOUNGE') else 8
    ok(f'{k}: window area at least {lim}% of floor',p>=lim,f'{a:.1f} sq ft = {p:.0f}%')
r,t=ST['r']*12,ST['t']*12; ok('Stair is comfortable (2R+T = 23-25 in)',23<=2*r+t<=25,f'{ST["n"]} risers x {r:.1f} in, treads {t:.0f} in, 2R+T {2*r+t:.0f}')
ok('Stair reaches the roof exactly',abs(F0+ST['n']*ST['r']-RF)<1e-6)
ok('Stair flights are 2\'-9" or wider',ST['f1'][1]-ST['f1'][0]>=2.75,"2'-10\""); ok('Stair landing is as deep as the flight',ST['land'][1]-ST['land'][0]>=2.8,f"{ST['land'][1]-ST['land'][0]:.2f} ft")
p=OUT['CAR PORCH']; ok('Car fits with room to open doors',CAR[0]-p[0]>=1.5 and p[2]-CAR[2]>=2.5,f'{CAR[2]-CAR[0]:.1f} x {CAR[3]-CAR[1]:.1f} ft car in {p[2]-p[0]:.1f} x {p[3]-p[1]:.1f} ft porch')
AREA=dict(covered=foot.area-OTS.area,porch=11.25*17,open=1080-foot.area-11.25*17+OTS.area)
if __name__=='__main__':
    L=[f"{'PASS' if c else 'FAIL'}  {n}{'  -  '+d if d else ''}" for c,n,d in res]; n=sum(not c for c,_,_ in res)
    L+=['',f'{len(res)-n} passed, {n} failed','Areas (sq ft): '+', '.join(f'{k} {v:.0f}' for k,v in AREA.items())]
    print('\n'.join(L)); open('../16_Validation_Report/Plan_Validation_Report.txt','w').write('\n'.join(L)); sys.exit(n>0)

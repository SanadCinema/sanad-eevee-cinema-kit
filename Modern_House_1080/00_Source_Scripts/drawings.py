import math, ezdxf, warnings; warnings.filterwarnings('ignore')
from ezdxf import units; from ezdxf.enums import TextEntityAlignment as TA; from ezdxf.render import MeshBuilder
from plan import *; from validate import AREA
O='../02_Architectural_Drawings/'; A='../12_AutoCAD/'
def new():
    d=ezdxf.new('R2010',setup=True); d.units=units.IN; d.header['$MEASUREMENT']=0; d.header['$LUNITS']=4; d.header['$LUPREC']=4; return d
RGB=dict(wall=(242,239,233),white=(250,250,248),stone=(62,65,70),wood=(150,95,58),glass=(143,195,217),metal=(35,37,40),floor=(214,206,194),marble=(225,222,216),paver=(170,166,160),soil=(95,72,52))
B=boxes()
# ---- 3D DXF
d=new(); ms=d.modelspace()
for n,m,x0,y0,z0,x1,y1,z1 in B:
    ly='3D-'+m.upper()
    if ly not in d.layers: L=d.layers.add(ly); L.rgb=RGB[m]; L.transparency=.5 if m=='glass' else 0
    k=MeshBuilder(); k.add_mesh(vertices=[(x*12,y*12,z*12) for z in(z0,z1) for x,y in((x0,y0),(x1,y0),(x1,y1),(x0,y1))],faces=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]); k.render_polyface(ms,dxfattribs={'layer':ly})
d.set_modelspace_vport(700); v=d.viewports.get('*Active')[0]; v.dxf.target=(180,200,110); v.dxf.direction=(-.8,-1.3,.7); v.dxf.render_mode=4
assert not d.audit().errors; d.saveas(A+'House_1080_3D_Structure.dxf')
# ---- 2D DXF
d=new(); ms=d.modelspace()
for n,c,w in(('A-WALL',7,50),('A-WALL-PATT',8,9),('A-DOOR',30,18),('A-GLAZ',4,18),('A-FURN',8,13),('A-TEXT',7,25),('A-TAG',5,18),('A-DIMS',1,13),('A-STAIR',3,18),('A-SITE',9,25),('A-ELEV',7,25),('A-TITL',7,35),('A-LED',40,30)): d.layers.add(n,color=c,lineweight=w)
fs=lambda v:(lambda i:f"{i//12}'-{i%12}\"")(int(round(v*12)))
ox=oy=0; P=lambda x,y:((x+ox)*12,(y+oy)*12)
def line(a,c,l,**k): ms.add_line(P(*a),P(*c),dxfattribs={'layer':l,**k})
def rect(x0,y0,x1,y1,l,**k): ms.add_lwpolyline([P(x0,y0),P(x1,y0),P(x1,y1),P(x0,y1)],close=True,dxfattribs={'layer':l,**k})
def text(s,x,y,h=.45,l='A-TEXT',al=TA.MIDDLE_CENTER,rot=0): ms.add_text(s,height=h*12,rotation=rot,dxfattribs={'layer':l,'style':'OpenSans'}).set_placement(P(x,y),align=al)
def dim(p1,p2,base,ang=0):
    v=abs(p2[0]-p1[0]) if ang==0 else abs(p2[1]-p1[1])
    ms.add_linear_dim(base=P(*base),p1=P(*p1),p2=P(*p2),angle=ang,text=fs(v),dimstyle='EZDXF',override=dict(dimtxt=4.6,dimasz=3,dimexe=2,dimexo=3,dimtad=1,dimgap=1.5,dimlfac=1,dimscale=1,dimlunit=4,dimblk='ARCHTICK',dimtxsty='OpenSans'),dxfattribs={'layer':'A-DIMS'}).render()
def chain(v,off,ax,ref):
    for a,c in zip(v,v[1:]): dim(*(((a,ref),(c,ref),(0,off)) if ax=='x' else ((ref,a),(ref,c),(off,0),90)))
polys=lambda g:[p for p in getattr(g,'geoms',[g]) if p.geom_type=='Polygon' and p.area>1e-4]
def walls(lv,extra=()):
    ws=[w for w in WALLS if w[0]==lv]; pr=[R(w[4],w[2],w[5],w[2]+w[3]) if w[1]=='H' else R(w[2],w[4],w[2]+w[3],w[5]) for w in ws]
    cut=[(R(o[0],w[2]-.01,o[0]+o[1],w[2]+w[3]+.01) if w[1]=='H' else R(w[2]-.01,o[0],w[2]+w[3]+.01,o[0]+o[1])) for w in ws for o in w[8]]
    W_=U(pr+[R(*e) for e in extra]).difference(U(cut))
    for g in polys(W_):
        for r in[g.exterior,*g.interiors]: ms.add_lwpolyline([P(*q) for q in r.coords[:-1]],close=True,dxfattribs={'layer':'A-WALL'})
        for b in rects(g): h=ms.add_hatch(color=8,dxfattribs={'layer':'A-WALL-PATT'}); h.paths.add_polyline_path([P(*q) for q in((b[0],b[1]),(b[2],b[1]),(b[2],b[3]),(b[0],b[3]))],is_closed=True)
    for w in ws:
        m=(lambda a,q:(a,q)) if w[1]=='H' else (lambda a,q:(q,a)); p,t=w[2],w[3]
        for s,wd,si,he,k,hg,sd,tag in w[8]:
            if k=='win':
                for q in(p,p+t/2,p+t): line(m(s,q),m(s+wd,q),'A-GLAZ')
            elif k=='open':
                for q in(p,p+t): line(m(s,q),m(s+wd,q),'A-FURN',linetype='DASHED',ltscale=8)
            else:
                h=s if hg=='s' else s+wd; o=1 if hg=='s' else -1; q=p+t if sd>0 else p; line(m(h,q),m(h,q+sd*wd),'A-DOOR')
                ms.add_lwpolyline([P(*m(h+o*wd*math.sin(i*math.pi/48),q+sd*wd*math.cos(i*math.pi/48))) for i in range(25)],dxfattribs={'layer':'A-DOOR'})
            if k!='open':
                off=-.55 if (tag in('W3','W4','W5','D7','V2','W7')) else .55
                if tag in TAG: c=TAG[tag]
                else: c=m(s+wd/2,(p+t+.45) if off>0 else p-.45)
                ms.add_circle(P(*c),4.6,dxfattribs={'layer':'A-TAG'}); text(tag,*c,.27,'A-TAG')
def stair():
    for i in range(9):
        y=ST['land'][1]+i*ST['t']
        for f in('f1','f2'): line((ST[f][0],y),(ST[f][1],y),'A-STAIR')
    rect(14.8,ST['land'][1],15,13.37,'A-STAIR')
TAG={'D1':(12.7,16.3),'D2':(20.8,4.4),'D3':(11.1,20.7),'D4':(20.6,12.7),'D5':(21.4,22.9),'D6':(27.2,21.1),'D7':(13.2,31.7),'D8':(6.9,20.2),'W1':(14.9,4.35),'W2':(25.7,2.45),'V1':(2.2,16.5),'W6':(28.7,14.15),'W7':(23.75,14.8),'V2':(28.7,15.42),'D9':(16.3,17.95)}
def furn():
    for r,k,x0,y0,x1,y1,f in FURN:
        rect(x0,y0,x1,y1,'A-FURN')
        c=lambda a,b_,c_,e:rect(a,b_,c_,e,'A-FURN')
        if k=='bed':
            hx=(x0+.35,x0+1.6) if f=='E' else (x1-1.6,x1-.35)
            for a in(.35,2.6): c(hx[0],y0+a,hx[1],y0+a+2)
        if k in('sofa3','sofa2','armchair'):
            b=.7
            if f=='S': line((x0,y1-b),(x1,y1-b),'A-FURN'); line((x0+b,y0),(x0+b,y1-b),'A-FURN'); line((x1-b,y0),(x1-b,y1-b),'A-FURN')
            else:
                xb=x0+b if f=='E' else x1-b; xf=x1 if f=='E' else x0
                line((xb,y0),(xb,y1),'A-FURN'); line((xb,y0+b),(xf,y0+b),'A-FURN'); line((xb,y1-b),(xf,y1-b),'A-FURN')
        if k=='wc':
            cx,cy=(x0+x1)/2,(y0+y1)/2; v=(0,.55) if f=='N' else (.55,0); e=(0,10) if f=='N' else (10,0)
            ms.add_ellipse(P(cx+v[0]*.5,cy+v[1]*.5),e,.7,dxfattribs={'layer':'A-FURN'})
        if k=='basin': ms.add_circle(P((x0+x1)/2,(y0+y1)/2),6,dxfattribs={'layer':'A-FURN'})
        lab={'wardrobe':'WARDROBE','fridge':'REF','linen':'STORAGE','tv':'TV','shower':'SHOWER','dining':'DINING','washer':'WM'}.get(k)
        if lab: text(lab,(x0+x1)/2,(y0+y1)/2,.26,'A-FURN',rot=90 if y1-y0>x1-x0 else 0)
    x0,y0,x1,y1=CAR; rect(x0,y0,x1,y1,'A-FURN'); rect(x0+.5,y0+3.4,x1-.5,y1-2.6,'A-FURN'); rect(17,28.9,18.4,30.3,'A-FURN'); rect(15.2,30.7,16.4,31.9,'A-FURN')
def site(): rect(0,0,30,36,'A-SITE',linetype='DASHED',ltscale=8)
frames=[]
def stamp(k): text(f'CONCEPT DRAWING - NOT FOR CONSTRUCTION   |   Sheet A-0{k} of 03   |   Rev P1, 2026-12-23   |   North direction: to be confirmed on site',15,-9.5,.34,'A-DIMS')
# sheet 1 ground floor
site(); walls('G',[(0,0,.9,1.1),(11.25,0,12,.9)]); furn(); stair()
for e in E:
    if e[0].startswith('Boundary') and 'Cope' not in e[0]: rect(e[2],e[3],e[5],e[6],'A-SITE')
    if e[0].startswith('Step'): rect(e[2],e[3],e[5],e[6],'A-STAIR')
text('ENTRANCE',13.35,15.55,.22); text('LOBBY',13.35,15.15,.22); text('STORE',16.1,11.3,.22); text('UNDER',16.1,10.45,.22); text('LAUNDRY',4.2,34.4,.26); line((15,13.4),(17.8,13.4),'A-DOOR'); line((.95,.25),(11.2,.25),'A-DOOR'); line((18.5,.25),(21.7,.25),'A-DOOR'); line((13.4,12.9),(13.4,5.2),'A-STAIR'); line((13.4,5.2),(17.4,5.2),'A-STAIR'); line((17.4,5.2),(17.4,12.6),'A-STAIR'); text('UP',12.6,12.95,.26,'A-STAIR')
pos={'DRAWING ROOM':(23.3,9.4),'FAMILY LOUNGE':(20.6,19.4),'KITCHEN':(14,28.6),'BEDROOM 1':(8.2,24.9),'BATH 1':(4.3,21.05),'DRESSING LOBBY':(9.7,22.95),'BEDROOM 2':(24.9,28.6),'BATH 2':(27.9,18.9),'O.T.S.':(27.9,14.6),'STAIR HALL':(13.4,8.6),'CAR PORCH':(5.2,9.3),'FRONT WALK':(15.2,2),'REAR YARD':(15,34.6)}
for n,(x0,y0,x1,y1) in {**ROOMS,**OUT}.items():
    x,y=pos[n]; sm=n in('BATH 1','BATH 2','DRESSING LOBBY','O.T.S.','STAIR HALL','FRONT WALK','KITCHEN'); h=.2 if n=='BATH 1' else .27 if sm else .4
    if n in('STAIR HALL',): text('STAIR',x,y+.2,.27); continue
    if n=='FRONT WALK': text('ENTRANCE WALK',x,y,.27); continue
    if n=='O.T.S.': text('O.T.S.',26.4,15,.24); text(f'{fs(x1-x0)} x {fs(y1-y0)}',26.4,14.6,.2); continue
    text(n,x,y+h*.75,h); text(f'{fs(x1-x0)} x {fs(y1-y0)}',x,y-h*.75,h*.82)
chain((0,11.25,18,30),-2.2,'x',0); chain((0,30),-4.4,'x',0); chain((0,11.8,18.8,30),38.2,'x',36); 
chain((0,17,22.1,33,36),-2.4,'y',0); chain((0,36),-4.8,'y',0); chain((0,3,13.5,22,33,36),32.4,'y',30)
text('30\'-0" WIDE FRONT  /  ROAD SIDE',15,-5.6,.4,'A-SITE'); text('GROUND FLOOR PLAN',15,-7.2,.95,'A-TITL'); text(f"Plot 1080 sq ft (30' x 36')   Covered {AREA['covered']:.0f} sq ft + porch {AREA['porch']:.0f} sq ft   Room sizes are clear, wall to wall",15,-8.6,.4); stamp(1); frames.append(0)
# sheet 2 roof
ox=55; site(); walls('R'); stair(); pp=U([R(e[2],e[3],e[5],e[6]) for e in E if e[0] in('Parapet_L','Parapet_L_Porch','Parapet_Rear','Parapet_R','Parapet_Porch','Parapet_Front','OTS_Curb_S','OTS_Curb_N','OTS_Curb_W','Porch_Fascia','Porch_Pier_Cap')])
for g in polys(pp):
    for r in[g.exterior,*g.interiors]: ms.add_lwpolyline([P(*q) for q in r.coords[:-1]],close=True,dxfattribs={'layer':'A-WALL'})
text('ROOF TERRACE',14,25.5,.5); text('Future first floor above this slab',14,24.6,.36); text('PORCH ROOF',5.6,9,.4); text('O.T.S. (open to sky)',26.9,14.8,.26); text('ROOF',24,8.5,.4); text('DN',16.4,13.9,.3,'A-STAIR')
chain((0,11.25,18.175,30),-2.2,'x',0); chain((0,30),-4.4,'x',0); chain((0,3,17.45,33),-2.4,'y',0); chain((0,33),-4.8,'y',0)
text('ROOF PLAN  (STAIR READY FOR FIRST FLOOR)',15,-7.2,.8,'A-TITL'); text('Stair tower roof +20\'-7"   Roof slab +12\'-0"   Parapet +15\'-6"',15,-8.6,.4); stamp(2); frames.append(55)
# sheet 3 front elevation, hidden-line projection of the 3D model
ox=110; G={}; occ=Polygon()
for w in WALLS:
    if w[1]=='H' and w[2]==3:
        for s,wd,si,he,k,*_ in w[8]:
            z=w[6]; m='glass' if k=='win' else 'door'; B.append(('o',m,s,3.3,z+si,s+wd,3.4,z+he))
            if k=='win':
                n=max(1,round(wd/3.2))
                for i in range(n+1): x=s+(wd-.15)*i/n; B.append(('f','metal',x,3.25,z+si,x+.15,3.3,z+he))
                for z_ in(si,he-.15): B.append(('f','metal',s,3.25,z+z_,s+wd,3.3,z+z_+.15))
for n,x0,x1 in(('g',.95,11.2),('w',18.55,21.65)):
    k=int((x1-x0)/.42)
    for i in range(k+1): x=x0+(x1-x0-.2)*i/k; B.append((n,'gate',x,.1,.6,x+.2,.3,7 if n=='g' else 6.2))
for i in range(5): B.append(('fin','wood',16.85+i*.28,2.6,.5,16.97+i*.28,2.85,20))
for n,m,x0,y0,z0,x1,y1,z1 in B:
    if y0<16.6 and m not in('soil',): G.setdefault((round(y0,2),m),[]).append(R(x0,z0,x1,z1))
fill=dict(stone=(105,109,115),wood=(196,150,112),glass=(205,228,238),door=(150,104,70),gate=(70,72,76))
for (y,m),r in sorted(G.items()):
    g=U(r)
    for p in polys(g.difference(occ).buffer(-.004).buffer(.004,join_style=2)):
        if m in fill:
            for b in rects(p): h=ms.add_hatch(dxfattribs={'layer':'A-ELEV'}); h.rgb=fill[m]; h.paths.add_polyline_path([P(*q) for q in((b[0],b[1]),(b[2],b[1]),(b[2],b[3]),(b[0],b[3]))],is_closed=True)
        for q in[p.exterior,*p.interiors]: ms.add_lwpolyline([P(*c) for c in q.coords[:-1]],close=True,dxfattribs={'layer':'A-GLAZ' if m=='glass' else 'A-ELEV'})
    if not n=='x': occ=U([occ,g])
for a in((.6,10.9,11.2,10.9),(18.3,10.82,29.3,10.82),(12,4.12,18.5,4.12),(21.7,4.12,30,4.12)): line(a[:2],a[2:],'A-LED')
line((-5,0),(35,0),'A-SITE',lineweight=50); chain((0,11.25,18.2,30),-2.2,'x',0); chain((0,F0,RF,15.5,20.6),32.4,'y',30)
text('FRONT ELEVATION',15,-5.6,.95,'A-TITL'); text('Orange lines = warm LED strips',15,-7,.4)
# schedule
y=36; text('DOOR AND WINDOW SCHEDULE',0,y,.6,'A-TITL',TA.LEFT); y-=1.2
NM={'D1':'Family entrance','D2':'Guest entrance','D3':'Bedroom 1 suite','D4':'Drawing to lounge','D5':'Bedroom 2','D6':'Bath 2','D7':'Kitchen yard door (glazed)','D8':'Bath 1','D9':'Roof door','W1':'Stair window (upper light 6\'-6")','W2':'Drawing room','W3':'Bedroom 1','W4':'Kitchen','W5':'Bedroom 2','W6':'Drawing to O.T.S.','W7':'Lounge to O.T.S.','V1':'Bath 1 ventilator','V2':'Bath 2 ventilator'}
SCH=sorted({o[7]:(o[7],NM[o[7]],fs(o[1]),fs(o[3]-o[2]),fs(o[2]) if o[4]=='win' else '-') for w in reversed(WALLS) for o in w[8] if o[4]!='open'}.values())
rows=[('TAG','LOCATION','WIDTH','HEIGHT','SILL')]+SCH; 
for i,r in enumerate(rows):
    c=0 if i<10 else 17; yy=y-(i if i<10 else i-9)*.75
    if i==10: [text(t,17+dx,y,.32,al=TA.LEFT) for t,dx in zip(rows[0],(0,1.6,8.6,11,13.5))]
    [text(t,c+dx,yy,.32,al=TA.LEFT) for t,dx in zip(r,(0,1.6,8.6,11,13.5))]
stamp(3); frames.append(110)
d.set_modelspace_vport(900,(900,150)); assert not d.audit().errors; d.saveas(A+'House_1080_2D_Drawings.dxf')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from ezdxf.addons.drawing import RenderContext,Frontend; from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
from ezdxf.addons.drawing.config import Configuration,BackgroundPolicy
fig=plt.figure(figsize=(11.69,14)); ax=fig.add_axes([0,0,1,1])
Frontend(RenderContext(d),MatplotlibBackend(ax),config=Configuration(background_policy=BackgroundPolicy.WHITE,lineweight_scaling=.8)).draw_layout(ms,finalize=False); ax.set_aspect('equal'); ax.axis('off')
with PdfPages(O+'House_1080_Drawings.pdf') as pdf:
    for i,o in enumerate(frames): ax.set_xlim((o-6.5)*12,(o+35.5)*12); ax.set_ylim(-10*12,(42*14/11.69-10)*12); pdf.savefig(fig); fig.savefig(O+f'Sheet_{i+1}.png',dpi=150)

"""Single source of truth for the 30' x 36' house. All values in feet. x = left->right seen from road, y = road->rear."""
from shapely.geometry import box as R, Polygon
from shapely.ops import unary_union as U
W,D=30,36
POR,F0,RF,MT=.5,1.5,12.0,20.0      # porch, finished floor, roof top, stair-tower wall top (above road)
SL=.5; T=RF-SL                      # slab, underside of slab
# wall: level, axis, offset, thickness, start, end, z0, z1, openings
# opening: start, width, sill, head, kind(door/gdoor/win/open), hinge(s/e), swing side(+1/-1), tag
WALLS=[
('G','V',0,.75,17,33,F0,T,[]),
('G','H',17,.75,.75,11.25,F0,T,[(1.2,2,7,8.5,'win',None,0,'V1')]),
('G','V',11.25,.75,3,17.75,F0,T,[(14,3,0,7.5,'door','e',1,'D1')]),
('G','V',11.625,.375,17.75,32.25,F0,T,[(19.1,2.8,0,7,'door','s',-1,'D3')]),
('G','H',3,.75,12,29.25,F0,T,[(13.2,3.4,6,10,'win',None,0,'W1'),(18.5,3.2,0,8,'door','s',1,'D2'),(22.6,6.3,.8,8.3,'win',None,0,'W2')]),
('G','V',29.25,.75,3,33,F0,T,[]),
('G','H',32.25,.75,.75,29.25,F0,T,[(3,5,2.5,7.5,'win',None,0,'W3'),(12.3,2.6,0,7.5,'gdoor','s',-1,'D7'),(15.3,3,3.5,7.5,'win',None,0,'W4'),(21.4,5.5,2.5,7.5,'win',None,0,'W5')]),
('G','V',17.8,.375,3.75,13.675,F0,T,[]),
('G','H',13.3,.375,18.175,29.25,F0,T,[(18.5,2.7,0,7,'door','s',-1,'D4'),(26,2.5,5,8,'win',None,0,'W6')]),
('G','V',24.3,.375,13.675,21.8,F0,T,[(13.9,1.8,3,8,'win',None,0,'W7')]),
('G','H',15.9,.375,24.675,29.25,F0,T,[(26,2,6,8,'win',None,0,'V2')]),
('G','H',21.8,.375,12,29.25,F0,T,[(12.3,5.9,0,8,'open',None,0,'O1'),(19.3,2.8,0,7,'door','s',1,'D5'),(26.4,2.4,0,7,'door','e',-1,'D6')]),
('G','V',18.6,.375,22.175,32.25,F0,T,[]),
('G','H',21.9,.375,.75,7.875,F0,T,[]),
('G','V',7.5,.375,17.75,21.9,F0,T,[(19.2,2.4,0,7,'door','e',-1,'D8')]),
# stair tower on the roof
('R','V',11.25,.75,3,17.45,RF,MT,[]),
('R','H',3,.75,12,18.175,RF,MT,[(13.2,3.4,0,6.5,'win',None,0,'W1')]),
('R','V',17.8,.375,3.75,16.7,RF,MT,[]),
('R','H',16.7,.75,12,18.175,RF,MT,[(14.95,2.7,0,7,'door','e',1,'D9')]),
]
ROOMS={ # clear internal sizes
'DRAWING ROOM':(18.175,3.75,29.25,13.3),'STAIR HALL':(12,3.75,17.8,13.675),'FAMILY LOUNGE':(12,13.675,24.3,21.8),
'KITCHEN':(12,22.175,18.6,32.25),'BEDROOM 1':(.75,22.275,11.625,32.25),'BATH 1':(.75,17.75,7.5,21.9),'DRESSING LOBBY':(7.875,17.75,11.625,22.275),
'BEDROOM 2':(18.975,22.175,29.25,32.25),'BATH 2':(24.675,16.275,29.25,21.8),'O.T.S.':(24.675,13.675,29.25,15.9)}
OUT={'CAR PORCH':(.5,.5,11.25,17),'FRONT WALK':(12,.5,29.4,3),'REAR YARD':(.5,33,29.5,35.5)}
# opening tag -> spaces it must join
JOIN={'D1':('CAR PORCH','FAMILY LOUNGE'),'D2':('FRONT WALK','DRAWING ROOM'),'D3':('DRESSING LOBBY','FAMILY LOUNGE'),'D4':('DRAWING ROOM','FAMILY LOUNGE'),
'D5':('FAMILY LOUNGE','BEDROOM 2'),'D6':('BATH 2','BEDROOM 2'),'D7':('KITCHEN','REAR YARD'),'D8':('BATH 1','DRESSING LOBBY'),'O1':('FAMILY LOUNGE','KITCHEN'),
'W1':('FRONT WALK','STAIR HALL'),'W2':('FRONT WALK','DRAWING ROOM'),'W3':('BEDROOM 1','REAR YARD'),'W4':('KITCHEN','REAR YARD'),'W5':('BEDROOM 2','REAR YARD'),
'W6':('DRAWING ROOM','O.T.S.'),'W7':('FAMILY LOUNGE','O.T.S.'),'V1':('CAR PORCH','BATH 1'),'V2':('O.T.S.','BATH 2')}
# furniture: room, kind, x0,y0,x1,y1, direction the front faces
FURN=[
('DRAWING ROOM','sofa3',21.9,10.4,28.9,13.2,'S'),('DRAWING ROOM','armchair',26.5,4.3,29.1,6.8,'W'),('DRAWING ROOM','armchair',26.5,7.2,29.1,9.7,'W'),
('DRAWING ROOM','ctable',22.9,6.4,25.4,8.6,'S'),('DRAWING ROOM','console',18.2,7.3,19.4,10.2,'E'),
('FAMILY LOUNGE','sofa2',15.1,15.6,17.8,20.1,'E'),('FAMILY LOUNGE','ctable',19.6,15.6,21.2,18,'E'),('FAMILY LOUNGE','tv',23.2,16,24.28,20.4,'W'),
('KITCHEN','dining',16.2,22.4,18.6,25.9,'W'),('KITCHEN','chair',15.1,22.6,16.15,24,'E'),('KITCHEN','chair',15.1,24.3,16.15,25.7,'E'),('KITCHEN','chair',16.7,21.35,18.1,22.35,'N'),
('KITCHEN','fridge',16.2,26,18.6,28.5,'W'),('KITCHEN','counter_r',16.6,28.55,18.6,32.25,'W'),('KITCHEN','counter_b',15,30.25,16.6,32.25,'S'),
('BEDROOM 1','wardrobe',.77,22.3,5.9,24.25,'N'),('BEDROOM 1','bed',.77,26,7.4,31,'E'),('BEDROOM 1','night',.77,24.55,2.1,25.85,'E'),('BEDROOM 1','night',.77,31.1,2.1,32.2,'E'),('BEDROOM 1','dresser',10.3,26,11.6,29.5,'W'),
('DRESSING LOBBY','linen',7.9,17.77,11.6,18.95,'N'),
('BEDROOM 2','wardrobe',22.2,22.2,25.9,24.1,'N'),('BEDROOM 2','bed',22.6,26.1,29.23,31.1,'W'),('BEDROOM 2','night',27.9,24.75,29.23,26,'W'),('BEDROOM 2','night',27.9,31.15,29.23,32.2,'W'),('BEDROOM 2','dresser',19,27,20.3,30.5,'E'),
('REAR YARD','washer',.6,33.4,2.7,35.4,'S'),
('BATH 1','wc',3.6,17.77,5,19.95,'N'),('BATH 1','basin',5.2,17.77,6.9,19.2,'N'),('BATH 1','shower',.75,17.75,3.3,21.9,'E'),
('BATH 2','wc',24.69,18.8,26.9,20.2,'E'),('BATH 2','basin',24.69,20.35,26.1,21.75,'E'),('BATH 2','shower',24.675,16.275,29.25,18.5,'N'),
]
CAR=(2.3,1.2,8.1,15.9)
# dog-leg stair, 18 risers of 7", 8 treads of 10" per flight, 2'-10" flights
ST=dict(n=18,r=(RF-F0)/18,t=10/12,y0=13.3+.07,land=(3.75,13.37-8*10/12),f1=(12,14.8),f2=(15,17.8))
HOLE=U([R(12,3.75,17.8,13.37),R(13.2,2.9,16.6,3.76)]); OTS=R(*ROOMS['O.T.S.'])
ROOF=U([R(0,.6,11.2,33),R(11.2,3,30,33)]).difference(U([HOLE,OTS]))
SLABG=U([R(0,17,12,33),R(11.25,3,30,33)]).difference(OTS)
def segs(w):
    """solid boxes (x0,y0,z0,x1,y1,z1) of a wall around its openings"""
    l,d,p,t,a,c,z,top,ops=w; o_=[]
    def put(s,e,z0,z1):
        if e-s>1e-6 and z1-z0>1e-6: o_.append((s,p,z0,e,p+t,z1) if d=='H' else (p,s,z0,p+t,e,z1))
    cur=a
    for s,wd,si,he,*_ in sorted(ops):
        put(cur,s,z,top); put(s,s+wd,z,z+si); put(s,s+wd,z+he,top); cur=s+wd
    put(cur,c,z,top); return o_
def rects(poly):
    xs=sorted({round(x,4) for g in getattr(poly,'geoms',[poly]) for r in [g.exterior,*g.interiors] for x,_ in r.coords}); o=[]
    for x0,x1 in zip(xs,xs[1:]):
        c=poly.intersection(R(x0,-99,x1,99))
        for g in getattr(c,'geoms',[c]):
            if g.area>1e-6: o.append(g.bounds)
    return o
# ---- elevation, site and roof pieces: name, material, x0,y0,z0,x1,y1,z1
E=[
('Porch_Fascia','white',0,0,11,11.25,.6,13.4),('Porch_Soffit','wood',.02,.6,11.36,11.24,16.98,11.5),('Porch_Column','stone',0,0,0,.9,1.1,11),('Porch_Pier','stone',11.25,0,0,12,.9,11),('Porch_Pier_Cap','white',11.25,0,11,12,.6,13.4),
('Tower_Clad_L','stone',11.2,2.85,.5,13.2,3,20),('Tower_Clad_R','stone',16.6,2.85,.5,18.2,3,20),('Tower_Clad_B','stone',13.2,2.85,.5,16.6,3,7.5),('Tower_Clad_T','stone',13.2,2.85,18.5,16.6,3,20),
('Tower_Roof','white',10.7,2.2,20,18.7,18,20.6),
('Canopy_Top','white',18.2,1.2,10.9,30,3,12.4),('Canopy_Fin','white',29.4,1.2,0,30,3,10.9),
('Wood_Band','wood',18.2,2.9,9.85,29.4,3,10.9),('Wood_Panel','wood',21.75,2.9,1.5,22.55,3,9.85),('Wood_Over_Door','wood',18.2,2.9,9.55,21.75,3,9.85),
('Parapet_Front','white',18.2,2.9,12,30,3.3,13.2),('Parapet_Rail_Glass','glass',18.3,3.05,13.2,29.9,3.12,15.2),('Parapet_Rail_Top','metal',18.3,3.02,15.2,29.9,3.15,15.3),
('Parapet_L','white',0,17,12,.5,33,15.5),('Parapet_L_Porch','white',0,.6,12,.5,17,13.4),('Porch_Rail_Glass','glass',.2,.25,13.4,11.2,.32,15.2),('Porch_Rail_Glass_Side','glass',.2,.32,13.4,.27,17,15.2),('Porch_Rail_Top','metal',.16,.22,15.2,11.2,.35,15.3),('Porch_Rail_Top_Side','metal',.16,.35,15.2,.31,17,15.3),('Parapet_Rear','white',.5,32.5,12,30,33,15.5),('Parapet_R','white',29.5,3.3,12,30,32.5,15.5),('Parapet_Porch','white',.5,.6,12,11.25,1,13.4),
('OTS_Curb_S','white',24.3,13.3,12,29.5,13.675,15.5),('OTS_Curb_N','white',24.3,15.9,12,29.5,16.275,15.5),('OTS_Curb_W','white',24.3,13.675,12,24.675,15.9,15.5),
('Boundary_F1','stone',12,0,0,18.5,.5,4.2),('Boundary_F2','stone',21.7,0,0,30,.5,4.2),('Boundary_Cope1','white',12,-.06,4.2,18.5,.56,4.4),('Boundary_Cope2','white',21.7,-.06,4.2,30,.56,4.4),
('Boundary_L','white',0,1.1,0,.5,17,7.5),('Boundary_R','white',29.5,.5,0,30,1.2,4.2),('Boundary_RL','white',0,33,0,.5,36,7.5),('Boundary_RR','white',29.5,33,0,30,36,7.5),('Boundary_Rear','white',.5,35.5,0,29.5,36,7.5),
('Porch_Floor','paver',.5,0,0,11.25,17,.5),('Porch_Edge','paver',11.25,.9,0,12,3,.5),('Walk','paver',12,1.25,0,21.8,3,.5),('Walk_Gate','paver',18.5,0,0,21.7,1.25,.5),('Rear_Floor','paver',.5,33,0,29.5,35.5,.5),('OTS_Floor','paver',24.675,13.675,0,29.25,15.9,1.3),
('Bed1_Soil','soil',12,.5,0,18.5,1.25,.55),('Bed2_Soil','soil',21.8,.5,0,29.4,3,.55),
('Store_Lintel','wall',15,13.3,F0+7,17.8,13.5,10.3),('Laundry_Canopy','metal',.5,33,9,3.2,35.6,9.12),
('Step_Guest','marble',18.2,1.95,.5,21.8,3,1.0),('Step_Family','marble',10.2,13.8,.5,11.25,17,1.0),('Step_Yard','marble',12,33,.5,15.2,34,1.0),
]
def boxes():
    o=[(f'Wall_{i:02d}_{w[0]}','wall',*s) for i,w in enumerate(WALLS) for s in segs(w)]
    o+=[('Floor_Slab','floor',a,b,0,c,d,F0) for a,b,c,d in rects(SLABG)]+[('Roof_Slab','white',a,b,T,c,d,RF) for a,b,c,d in rects(ROOF)]
    r,t=ST['r'],ST['t']
    for i in range(8):
        y=ST['y0']-(i+1)*t; o.append(('Stair_F1','marble',ST['f1'][0],y,F0+max(0,(i-.0)*r-.5) if i>0 else F0,ST['f1'][1],y+t,F0+(i+1)*r))
        y=ST['land'][1]+i*t; o.append(('Stair_F2','marble',ST['f2'][0],y,F0+(9+i)*r-.5,ST['f2'][1],y+t,F0+(10+i)*r))
    o.append(('Stair_Landing','marble',12,3.75,F0+9*r-.5,17.8,ST['land'][1],F0+9*r))
    return o+E

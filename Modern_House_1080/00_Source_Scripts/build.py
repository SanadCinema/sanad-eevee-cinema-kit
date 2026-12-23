import bpy, math, random, numpy as np, sys
from mathutils import Vector, Matrix
from plan import *
S=.3048; random.seed(7); rng=np.random.default_rng(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.name='DAY'
COL={}
def col(n):
    if n not in COL: COL[n]=bpy.data.collections.new(n); sc.collection.children.link(COL[n])
    return COL[n]
for n in('01_SITE','02_WALLS','03_ROOF','04_DOORS_WINDOWS','05_ELEVATION','06_FURNITURE','07_LANDSCAPE','08_CAR','09_CONTEXT','10_LIGHTS_ALWAYS'): col(n)
# ================= MATERIALS (all procedural, no external files)
M={}
class N:
    def __init__(s,name,**p):
        s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.b=next(n for n in s.t.nodes if n.type=='BSDF_PRINCIPLED'); M[name]=s.m; s.set(**p)
    def set(s,**p):
        for k,v in p.items(): s.b.inputs[k.replace('_',' ')].default_value=(*v,1) if isinstance(v,tuple) and len(v)==3 else v
    def n(s,ty,props={},**inp):
        x=s.t.nodes.new('ShaderNode'+ty)
        for k,v in props.items(): setattr(x,k,v)
        for k,v in inp.items():
            i=x.inputs[k.replace('_',' ')]
            if hasattr(v,'is_output'): s.t.links.new(v,i)
            else: i.default_value=(*v,1) if isinstance(v,tuple) and len(v)==3 and i.type=='RGBA' else v
        return x
    def link(s,o,k): s.t.links.new(o,s.b.inputs[k])
    def uv(s,mode,sc=(1,1)):
        """wall: u=x+y v=z ; floor: u=x v=y ; up: planks standing vertically"""
        g=s.n('TexCoord').outputs['Object']; q=s.n('SeparateXYZ',Vector=g); a=s.n('Math',{'operation':'ADD'}); s.t.links.new(q.outputs[0],a.inputs[0]); s.t.links.new(q.outputs[1],a.inputs[1])
        u,v={'wall':(a.outputs[0],q.outputs[2]),'floor':(q.outputs[0],q.outputs[1]),'floorR':(q.outputs[1],q.outputs[0]),'up':(q.outputs[2],a.outputs[0])}[mode]
        return s.n('CombineXYZ',X=u,Y=v).outputs[0]
    def mul(s,v,k): x=s.n('VectorMath',{'operation':'MULTIPLY'}); s.t.links.new(v,x.inputs[0]); x.inputs[1].default_value=k; return x.outputs[0]
    def ramp(s,f,*st):
        r=s.n('ValToRGB',Fac=f); e=r.color_ramp.elements
        while len(e)<len(st): e.new(.5)
        for q,(p,c) in zip(e,st): q.position=p; q.color=(*c,1)
        return r.outputs[0]
    def bump(s,h,st=.3,d=.01): s.link(s.n('Bump',Height=h,Strength=st,Distance=d).outputs['Normal'],'Normal')
    def mix(s,f,a,b,mode='MIX'):
        x=s.n('Mix',{'data_type':'RGBA','blend_type':mode}); 
        for i,v in((0,f),(6,a),(7,b)):
            if hasattr(v,'is_output'): s.t.links.new(v,x.inputs[i])
            else: x.inputs[i].default_value=(*v,1) if isinstance(v,tuple) else v
        return x.outputs[2]
    def noise(s,v,scale,det=4,rough=.5): return s.n('TexNoise',Vector=v,Scale=scale,Detail=float(det),Roughness=rough).outputs[0]
def plaster(n,c,dirt=.94):
    k=N(n,Roughness=.75); o=k.n('TexCoord').outputs['Object']; a=k.noise(o,.8,6); k.link(k.ramp(a,(.3,tuple(x*dirt for x in c)),(.7,c)),'Base Color'); k.bump(k.noise(o,180,3),.12,.002)
plaster('wall',(.80,.785,.755)); plaster('white',(.83,.825,.81)); plaster('neigh',(.55,.52,.47),.8); plaster('neigh2',(.42,.40,.38),.8)
def brick(k,v,w,h,mort,c1,c2,cm,off=.5,bias=0): return k.n('TexBrick',{'offset':off},Vector=v,Color1=c1,Color2=c2,Mortar=cm,Scale=1.,Mortar_Size=mort,Mortar_Smooth=.1,Bias=float(bias),Brick_Width=w,Row_Height=h)
k=N('stone',Roughness=.62); v=k.uv('wall'); b=brick(k,v,.62,.155,.003,(.028,.030,.034),(.075,.078,.085),(.008,.008,.009)); ns=k.noise(k.n('TexCoord').outputs['Object'],9,8,.65)
k.link(k.mix(.55,b.outputs[0],k.ramp(ns,(.3,(.35,.35,.35)),(.7,(1,1,1))),'MULTIPLY'),'Base Color'); h=k.n('Math',{'operation':'SUBTRACT'}); k.t.links.new(ns,h.inputs[0]); k.t.links.new(b.outputs[1],h.inputs[1]); k.bump(h.outputs[0],.55,.012)
def wood(n,mode,c1,c2,plank=(2.2,.14),rough=.42,mort=.0025,coat=0.):
    k=N(n,Roughness=rough,Coat_Weight=coat); v=k.uv(mode); b=brick(k,v,*plank,mort,(.75,.75,.75),(1,1,1),(.12,.12,.12),.37)
    sh=k.n('VectorMath',{'operation':'ADD'}); k.t.links.new(k.mul(v,(1.3,26,1)),sh.inputs[0]); k.t.links.new(k.mul(b.outputs[0],(9,9,9)),sh.inputs[1])
    g=k.noise(sh.outputs[0],2.2,6,.6); k.link(k.mix(1.,k.ramp(g,(.28,c1),(.72,c2)),b.outputs[0],'MULTIPLY'),'Base Color'); k.bump(b.outputs[1],-.35,.004)
wood('wood','wall',(.17,.070,.026),(.40,.19,.080)); wood('wood_v','up',(.17,.070,.026),(.40,.19,.080),(3,.5)); wood('oak_floor','floorR',(.27,.155,.075),(.46,.30,.165),(1.5,.15),.32,.0015,.15)
wood('walnut','wall',(.085,.040,.020),(.20,.10,.050),(3,1.2),.35); wood('oak','wall',(.32,.20,.105),(.50,.34,.19),(3,1.2),.4); wood('door_wood','up',(.13,.055,.022),(.30,.14,.060),(3,.45),.35)
k=N('floor',Roughness=.12,Specular_IOR_Level=.5); v=k.uv('floor'); b=brick(k,v,.8,.8,.0018,(.66,.62,.56),(.71,.67,.61),(.36,.33,.29),0.); vv=k.noise(k.n('TexCoord').outputs['Object'],1.6,10,.72); k.link(k.mix(1.,b.outputs[0],k.ramp(vv,(.40,(.80,.77,.73)),(.5,(1,1,1)),(.60,(.90,.88,.85))),'MULTIPLY'),'Base Color')
k=N('bath_tile',Roughness=.25); b=brick(k,k.uv('floor'),.3,.3,.003,(.20,.205,.21),(.25,.255,.26),(.42,.42,.41),0.); k.link(b.outputs[0],'Base Color'); k.bump(b.outputs[1],-.3,.003)
k=N('wall_tile',Roughness=.12); b=brick(k,k.uv('wall'),.6,.3,.002,(.70,.69,.66),(.75,.74,.71),(.5,.49,.47),0.); k.link(b.outputs[0],'Base Color')
k=N('marble',Roughness=.15); o=k.n('TexCoord').outputs['Object']; k.link(k.ramp(k.noise(o,2.5,12,.75),(.44,(.72,.70,.67)),(.5,(.48,.46,.44)),(.545,(.74,.72,.69))),'Base Color')
k=N('paver',Roughness=.7); b=brick(k,k.uv('floor'),.6,.6,.004,(.34,.33,.31),(.42,.405,.38),(.13,.12,.11),0.); ns=k.noise(k.n('TexCoord').outputs['Object'],14,6); k.link(k.mix(.35,b.outputs[0],k.ramp(ns,(.3,(.6,.6,.6)),(.7,(1,1,1))),'MULTIPLY'),'Base Color'); k.bump(b.outputs[1],-.5,.004)
k=N('kerb_paver',Roughness=.85); b=brick(k,k.uv('floor'),.2,.1,.003,(.30,.22,.18),(.40,.35,.30),(.12,.11,.10)); k.link(b.outputs[0],'Base Color'); k.bump(b.outputs[1],-.6,.004)
k=N('asphalt',Roughness=.88); o=k.n('TexCoord').outputs['Object']; k.link(k.mix(.6,k.ramp(k.noise(o,.35,5),(.3,(.045,.045,.048)),(.7,(.085,.084,.082))),k.ramp(k.noise(o,220,2),(.35,(.4,.4,.4)),(.65,(1.2,1.2,1.2))),'MULTIPLY'),'Base Color'); k.bump(k.noise(o,160,2),.5,.006)
k=N('soil',Roughness=.95); o=k.n('TexCoord').outputs['Object']; k.link(k.ramp(k.noise(o,20,5),(.3,(.035,.022,.013)),(.7,(.09,.058,.036))),'Base Color'); k.bump(k.noise(o,40,5),.8,.03)
k=N('turf',Roughness=.95); o=k.n('TexCoord').outputs['Object']; k.link(k.ramp(k.noise(o,1.1,7,.7),(.3,(.045,.085,.018)),(.7,(.11,.16,.035))),'Base Color'); k.bump(k.noise(o,90,4),.9,.03)
def plain(n,c,r=.5,metal=0.,**p): return N(n,Base_Color=c,Roughness=r,Metallic=metal,**p)
plain('metal',(.018,.019,.021),.38,.6); plain('chrome',(.8,.8,.8),.12,1.); plain('steel',(.55,.56,.57),.28,1.); plain('brass',(.75,.50,.22),.25,1.); plain('ceramic',(.86,.86,.85),.08,0.,Coat_Weight=.5)
plain('lacquer',(.72,.71,.68),.22); plain('graphite',(.055,.058,.063),.3); plain('quartz',(.80,.79,.77),.12); plain('black_glass',(.006,.006,.007),.05); plain('rubber',(.015,.015,.015),.8); plain('mirror',(.92,.93,.93),.02,1.); plain('line_paint',(.6,.6,.57),.7); plain('tank',(.02,.05,.10),.4); plain('pot',(.60,.58,.55),.6)
k=plain('paint',(.62,.63,.64),.28,.55,Coat_Weight=1.,Coat_Roughness=.03)
plain('headlamp',(.85,.88,.9),.08,.2); plain('taillamp',(.35,.01,.01),.15)
def fabric(n,c,s=450): 
    k=N(n,Roughness=.92,Sheen_Weight=.25); o=k.n('TexCoord').outputs['Object']; k.link(k.ramp(k.noise(o,3,4),(.3,tuple(x*.82 for x in c)),(.7,c)),'Base Color'); k.bump(k.noise(o,s,2),.35,.002)
fabric('sofa',(.36,.33,.29)); fabric('sofa_dark',(.085,.095,.11)); fabric('cushion_rust',(.42,.13,.045)); fabric('cushion_cream',(.66,.60,.50)); fabric('linen_white',(.74,.72,.68)); fabric('duvet_grey',(.30,.32,.34)); fabric('duvet_sand',(.50,.40,.29)); fabric('curtain',(.62,.58,.51)); fabric('rug',(.40,.37,.33),120); fabric('rug_dark',(.13,.14,.155),120); fabric('headboard',(.20,.185,.165))
k=N('art',Roughness=.6); o=k.n('TexCoord').outputs['Object']; k.link(k.ramp(k.noise(o,2.2,2,.4),(.36,(.62,.56,.46)),(.47,(.42,.14,.05)),(.52,(.04,.06,.08)),(.6,(.66,.61,.53))),'Base Color')
def leaf(n,c1,c2):
    k=N(n,Roughness=.5,Transmission_Weight=0.); r=k.n('ObjectInfo').outputs['Random']; g=k.n('NewGeometry').outputs['Random Per Island']; c=k.ramp(g,(0,c1),(1,c2)); k.link(c,'Base Color')
    tr=k.n('BsdfTranslucent',Color=c); mx=k.n('MixShader',Fac=.3); k.t.links.new(k.b.outputs[0],mx.inputs[1]); k.t.links.new(tr.outputs[0],mx.inputs[2]); out=next(n for n in k.t.nodes if n.type=='OUTPUT_MATERIAL'); k.t.links.new(mx.outputs[0],out.inputs[0])
leaf('leaf',(.025,.075,.012),(.085,.17,.030)); leaf('leaf_dark',(.012,.045,.010),(.040,.10,.022)); leaf('grass',(.055,.13,.018),(.15,.23,.050)); leaf('flower',(.62,.05,.12),(.80,.22,.32)); plain('bark',(.10,.070,.045),.9)
k=N('glass',Roughness=0.); g=k.n('BsdfGlossy',Roughness=.01,Color=(1.,1.,1.)); tr=k.n('BsdfTransparent',Color=(.86,.91,.92)); bf=k.n('NewGeometry').outputs['Backfacing']; ior=k.n('MapRange',Value=bf); ior.inputs[3].default_value=1.52; ior.inputs[4].default_value=1/1.52; fr=k.n('Fresnel',IOR=ior.outputs[0]); mx=k.n('MixShader',Fac=fr.outputs[0]); k.t.links.new(tr.outputs[0],mx.inputs[1]); k.t.links.new(g.outputs[0],mx.inputs[2]); k.t.links.new(mx.outputs[0],next(n for n in k.t.nodes if n.type=='OUTPUT_MATERIAL').inputs[0])
def emit(n,c,s): k=N(n); k.set(Base_Color=c,Emission_Color=c,Emission_Strength=s)
emit('led',(1.,.60,.27),9.); emit('lamp',(1.,.72,.44),4.); emit('screen',(.02,.035,.05),.4)
# ================= GEOMETRY HELPERS
def obj(n,vs,fs,mat,c,smooth=False,parent=None,loc=(0,0,0)):
    me=bpy.data.meshes.new(n); me.from_pydata(vs,[],fs); me.materials.append(M[mat]); me.update()
    if smooth: me.shade_smooth()
    o=bpy.data.objects.new(n,me); o.location=loc; COL[c].objects.link(o)
    if parent: o.parent=parent
    return o
CF=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
def boxmesh(n,bs,mat,c,bev=0):
    vs=[];fs=[]
    for x0,y0,z0,x1,y1,z1 in bs:
        k=len(vs); vs+=[(x*S,y*S,z*S) for z in(z0,z1) for x,y in((x0,y0),(x1,y0),(x1,y1),(x0,y1))]; fs+=[tuple(i+k for i in f) for f in CF]
    o=obj(n,vs,fs,mat,c)
    if bev: bevel(o,bev,2)
    return o
def bevel(o,w,seg=3):
    b=o.modifiers.new('Bevel','BEVEL'); b.width=w*S; b.segments=seg; b.limit_method='ANGLE'; o.data.shade_smooth(); return o
CUR=[None,'06_FURNITURE']   # current parent, collection
def P(n,x0,y0,z0,x1,y1,z1,mat,bev=.02,seg=2):
    x0,x1=min(x0,x1),max(x0,x1); y0,y1=min(y0,y1),max(y0,y1)
    h=((x1-x0)/2*S,(y1-y0)/2*S,(z1-z0)/2*S); vs=[(a*h[0],b*h[1],c*h[2]) for c in(-1,1) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]
    o=obj(n,vs,CF,mat,CUR[1],parent=CUR[0],loc=((x0+x1)/2*S,(y0+y1)/2*S,(z0+z1)/2*S))
    if bev and mat!='mirror': bevel(o,min(bev,.45*min(x1-x0,y1-y0,z1-z0)),seg)
    return o
def soft(n,x0,y0,z0,x1,y1,z1,mat,puff=.35,p=5,wr=0.,rot=None):
    """upholstery cushion: subdivided superellipsoid slab"""
    k=14; vs=[];fs=[];ix={}
    h=((x1-x0)/2*S,(y1-y0)/2*S,(z1-z0)/2*S)
    def vid(a,b,c):
        key=(a,b,c)
        if key not in ix:
            q=np.array([a,b,c])/k*2-1; r=(abs(q)**p).sum()**(1/p); q=q/max(r,1e-6)*max(abs(q)); e=max(abs(q[0]),abs(q[1])); q[2]*=1-puff*e**4
            w=wr*(math.sin(q[0]*7+q[1]*3)+.6*math.sin(q[1]*11-q[0]*4)+.5*math.sin(q[0]*17+q[1]*13)) if c>k/2 else 0
            ix[key]=len(vs); vs.append((q[0]*h[0],q[1]*h[1],q[2]*h[2]+w*S))
        return ix[key]
    for i in range(k):
        for j in range(k):
            for ax in range(3):
                for s in(0,k):
                    def f(u,v): t=[u,v]; t.insert(ax,s); return vid(*t)
                    q=(f(i,j),f(i+1,j),f(i+1,j+1),f(i,j+1)); fs.append(q if (s==k)^(ax==1) else q[::-1])
    o=obj(n,vs,fs,mat,CUR[1],True,CUR[0],((x0+x1)/2*S,(y0+y1)/2*S,(z0+z1)/2*S))
    if rot: o.rotation_euler=rot
    return o
def lathe(n,x,y,z,prof,mat,sx=1,sy=1,seg=40):
    vs=[(r*sx*math.cos(a)*S,r*sy*math.sin(a)*S,h*S) for r,h in prof for a in[2*math.pi*i/seg for i in range(seg)]]; m=len(prof)
    fs=[(j*seg+i,j*seg+(i+1)%seg,(j+1)*seg+(i+1)%seg,(j+1)*seg+i) for j in range(m-1) for i in range(seg)]+[tuple(range(seg))[::-1],tuple(range((m-1)*seg,m*seg))]
    o=obj(n,vs,fs,mat,CUR[1],False,CUR[0],(x*S,y*S,z*S)); b=o.modifiers.new('Bevel','BEVEL'); b.width=.012*S; b.segments=2; o.data.shade_smooth(); return o
def tube(n,pts,r,mat,c=None):
    cu=bpy.data.curves.new(n,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=r*S; cu.bevel_resolution=4; sp=cu.splines.new('POLY'); sp.points.add(len(pts)-1)
    for q,p in zip(sp.points,pts): q.co=(*[v*S for v in p],1)
    cu.materials.append(M[mat]); cu.use_fill_caps=True; o=bpy.data.objects.new(n,cu); COL[c or CUR[1]].objects.link(o); o.parent=CUR[0]; return o
def prism(n,pts,x0,x1,mat,c):  # polygon in y,z extruded in x
    k=len(pts); vs=[(x*S,y*S,z*S) for x in(x0,x1) for y,z in pts]; return obj(n,vs,[tuple(range(k)),tuple(range(2*k-1,k-1,-1))]+[(i,i+k,(i+1)%k+k,(i+1)%k) for i in range(k)],mat,c)
def group(n,x,y,z,ang,c='06_FURNITURE'):
    e=bpy.data.objects.new(n,None); e.empty_display_size=.2; e.location=(x*S,y*S,z*S); e.rotation_euler.z=math.radians(ang); COL[c].objects.link(e); CUR[0]=e; CUR[1]=c; return e
# ================= STRUCTURE
by={}
for n,m,*b in boxes(): by.setdefault((n,m),[]).append(b)
for (n,m),bs in by.items():
    if n.startswith('Wall_'): c='02_WALLS' if n.endswith('G') else '03_ROOF'
    elif n in('Floor_Slab',) or n.startswith('Stair'): c='02_WALLS'
    elif n=='Roof_Slab' or n.startswith(('Parapet','OTS_Curb','Tower','Canopy','Porch_Fascia','Porch_Soffit','Porch_Pier_Cap')): c='03_ROOF'
    elif n.startswith('Wood_'): c='05_ELEVATION'
    else: c='01_SITE'
    big=n.startswith(('Wall_','Floor_','Roof_','Porch_Soffit','Wood_'))
    boxmesh(n,bs,m,c,0 if big else .02)
for n,mt in(('BEDROOM 1','oak_floor'),('BEDROOM 2','oak_floor'),('DRESSING LOBBY','oak_floor'),('BATH 1','bath_tile'),('BATH 2','bath_tile')):
    x0,y0,x1,y1=ROOMS[n]; boxmesh('Finish_'+n,[(x0,y0,F0-.01,x1,y1,F0+.02)],mt,'02_WALLS')
def lin(bs,n,mt,h=7): boxmesh(n,[(a,b,F0+.02,c,d,F0+h) for a,b,c,d in bs],mt,'02_WALLS')
lin([(.75,17.75,.79,21.9),(.79,21.86,7.5,21.9),(.79,17.75,1.2,17.79),(3.2,17.75,7.5,17.79)],'Bath1_Tiles','wall_tile'); lin([(29.21,16.275,29.25,21.8),(24.675,16.275,24.715,21.8),(24.715,16.275,26,16.315),(28,16.275,29.21,16.315)],'Bath2_Tiles','wall_tile')
# skirting + kitchen backsplash
boxmesh('Backsplash',[(18.56,22.4,F0+2.9,18.6,32.25,F0+4.9),(15,32.21,F0+2.9,18.56,32.25,F0+3.5)],'marble','02_WALLS')
# stair balustrade
r=ST['r']; y0=ST['y0']; yl=ST['land'][1]
prism('Store_Side_Wall',[(13.3,F0),(yl,F0),(yl,F0+9*r-.4),(13.3,F0+17*r-.5)],14.86,15,'wall','02_WALLS'); boxmesh('Store_Sliding_Door',[(15,13.36,F0+.03,16.38,13.44,F0+7),(16.42,13.36,F0+.03,17.8,13.44,F0+7)],'oak','04_DOORS_WINDOWS',.01); boxmesh('Store_Door_Pull',[(16.2,13.44,F0+2.8,16.26,13.5,F0+4.4),(16.54,13.44,F0+2.8,16.6,13.5,F0+4.4)],'brass','04_DOORS_WINDOWS'); prism('Stair_Glass_2',[(yl,F0+9*r+.3),(y0-.1,F0+18*r),(y0-.1,F0+18*r+3),(yl,F0+9*r+3)],14.94,14.98,'glass','03_ROOF')
tube('Stair_Handrail_1',[(14.88,y0-.3,F0+3.65),(14.88,yl,F0+9*r+3.05)],.07,'walnut','02_WALLS'); tube('Stair_Handrail_2',[(14.96,yl,F0+9*r+3.05),(14.96,y0,F0+18*r+3.05),(12,y0,RF+3.05)],.07,'walnut','03_ROOF')
boxmesh('Stair_Roof_Guard',[(12,y0,RF,14.9,y0+.05,RF+3)],'glass','03_ROOF')
# ================= DOORS + WINDOWS
def window(w,s,wd,si,he,tag):
    d,p,t,z=w[1],w[2],w[3],w[6]; f=.17; c=p+t/2; bs=[]; gl=[]
    B=lambda a,e,z0,z1,h:(a,c-h,z0,e,c+h,z1) if d=='H' else (c-h,a,z0,c+h,e,z1)
    z0,z1=z+si,z+he; n=max(1,round(wd/2.6)); bs+=[B(s,s+wd,z0,z0+f,.14),B(s,s+wd,z1-f,z1,.14)]
    for i in range(n+1): x=s+(wd-f)*i/n; bs.append(B(x,x+f,z0+f,z1-f,.13))
    gl.append(B(s+.05,s+wd-.05,z0+.05,z1-.05,.02)); cc='03_ROOF' if w[0]=='R' else '04_DOORS_WINDOWS'
    boxmesh(f'Window_{tag}_Frame',bs,'metal',cc,.01); boxmesh(f'Window_{tag}_Glass',gl,'glass',cc)
    if si>.5 and d=='H' and tag not in('W6','V2'): boxmesh(f'Window_{tag}_Sill',[(s-.1,p-.1 if p<17 else p+t-.2,z0-.12,s+wd+.1,p+.2 if p<17 else p+t+.12,z0)],'metal',cc,.01)
def door(w,s,wd,he,k,h,sd,tag):
    d,p,t,z=w[1],w[2],w[3],w[6]; cc='03_ROOF' if w[0]=='R' else '04_DOORS_WINDOWS'; f=.14
    B=lambda a,e,z0,z1:(a,p-.05,z0,e,p+t+.05,z1) if d=='H' else (p-.05,a,z0,p+t+.05,e,z1)
    fm='metal' if tag in('D1','D2','D7','D9') else 'walnut'
    boxmesh(f'Door_{tag}_Frame',[B(s,s+f,z,z+he),B(s+wd-f,s+wd,z,z+he),B(s+f,s+wd-f,z+he-f,z+he)],fm,cc,.01)
    hx=s+f if h=='s' else s+wd-f; q=(p+t-.08) if sd>0 else p+.08; L=wd-2*f; hz=he-f-.03
    # local leaf: runs along +x from hinge, thickness in y
    base={('H','s'):0,('H','e'):180,('V','s'):90,('V','e'):-90}[(d,h)]; opn=0 if tag in('D1','D2','D7','D9') else 78
    # turn direction so the leaf swings to side sd
    dirv=(1 if h=='s' else -1); turn=(sd*dirv if d=='H' else -sd*dirv)*opn
    e=group(f'Door_{tag}_Hinge',*((hx,q) if d=='H' else (q,hx)),z+.03,base+turn,cc)
    if k=='gdoor':
        for a in((0,0,.25,hz),(L-.25,0,L,hz),(.25,0,L-.25,.4),(.25,hz-.25,L-.25,hz)): P(f'{tag}_Stile',a[0],-.07,a[1],a[2],.07,a[3],'metal',.01)
        P(f'{tag}_Pane',.25,-.015,.4,L-.25,.015,hz-.25,'glass',0)
    else:
        P(f'{tag}_Leaf',0,-.07,0,L,.07,hz,'door_wood',.015)
        for y in(-.075,.075):
            if tag in('D1','D2'):
                for i in range(6): P(f'{tag}_Inlay',.35,y-.012,.9+i*1.1,L-.75,y+.012,.95+i*1.1,'brass',0)
            else:
                for zz in(1.2,3.4,5.6): P(f'{tag}_Groove',.05,y-.004,zz,L-.05,y+.004,zz+.03,'metal',0)
    for y in(-.2,.2):
        if tag in('D1','D2'): P(f'{tag}_Pull',L-.32,y-.04,1.4,L-.24,y+.04,5.6,'brass',.02)
        else: P(f'{tag}_Handle',L-.6,y-.03,3.2,L-.15,y+.03,3.28,'steel',.015)
    CUR[0]=None
for w in WALLS:
    for s,wd,si,he,k,h,sd,tag in w[8]:
        if k=='win': window(w,s,wd,si,he,tag+('_Upper' if w[0]=='R' else ''))
        elif k!='open': door(w,s,wd,he,k,h,sd,tag)
# ================= GATES + ELEVATION DETAIL
CUR[1]='05_ELEVATION'
def gate(n,x0,x1,z0,z1,nn):
    group(n,0,0,0,0,'05_ELEVATION'); y=.22; P(n+'_Bottom',x0,y-.09,z0,x1,y+.09,z0+.2,'metal'); P(n+'_Top',x0,y-.09,z1-.2,x1,y+.09,z1,'metal'); 
    for i in range(nn+1): x=x0+(x1-x0-.2)*i/nn; P(n+'_Post',x,y-.09,z0,x+.2,y+.09,z1,'metal')
    for i in range(nn):
        a=x0+(x1-x0-.2)*i/nn+.2; b_=x0+(x1-x0-.2)*(i+1)/nn; k=int((z1-z0-.4)/.36)
        P(n+'_Back',a,y+.03,z0+.2,b_,y+.05,z1-.2,'graphite',0)
        for j in range(k): zz=z0+.24+(z1-z0-.4)*j/k; P(n+'_Slat',a+.03,y-.06,zz,b_-.03,y+.02,zz+.27,'wood',.01)
    P(n+'_Pull',(x0+x1)/2-.45,y-.2,3,(x0+x1)/2-.35,y-.14,4.6,'brass',.02); CUR[0]=None
gate('Main_Gate',.95,11.2,.6,6.9,4); gate('Wicket_Gate',18.55,21.65,.6,6.2,1)
boxmesh('Wicket_Posts',[(18.3,-.02,0,18.55,.52,6.4),(21.65,-.02,0,21.9,.52,6.4),(18.3,-.02,6.2,21.9,.52,6.45)],'metal','05_ELEVATION',.01)
for i in range(5): boxmesh(f'Tower_Batten_{i}',[(16.85+i*.28,2.6,.5,16.97+i*.28,2.85,20)],'wood_v','05_ELEVATION',.01)
led=[('Porch',(.95,.62,10.9,11.2,.7,10.98)),('Canopy',(18.3,1.3,10.84,29.35,1.38,10.9)),('Canopy_Inner',(18.3,2.8,10.84,29.35,2.88,10.9)),('Fin',(29.33,1.35,1.5,29.4,1.42,10.84)),('Tower_L',(12.95,2.78,.7,13.02,2.85,19.9)),('Tower_Top',(11,2.35,19.93,18.5,2.43,20)),('Bound1',(12.05,-.05,4.12,18.3,.0,4.19)),('Bound2',(21.9,-.05,4.12,29.95,.0,4.19)),('Step',(18.3,1.96,.72,21.7,1.93+.0,.78)),('Porch_Rear',(.6,16.85,11.2,11.1,16.93,11.28))]
for n,b in led:
    a=list(b); a[1],a[4]=min(b[1],b[4]),max(b[1],b[4]); boxmesh('LED_'+n,[a],'led','05_ELEVATION')
dl=[(x,y,11.36) for x in(3,8.2) for y in(3.5,8.5,13.5)]+[(x,2.1,10.9) for x in(20,23.5,27)]
for i,(x,y,z) in enumerate(dl): lathe(f'Downlight_{i}',x,y,z-.05,[(.22,0),(.22,.05)],'metal',seg=24); lathe(f'Downlight_Lens_{i}',x,y,z-.06,[(.15,0),(.15,.02)],'lamp',seg=24)
for x in(17.45,): P('House_Number_Plate',12.4,-.03,2.4,14.2,.01,3.4,'metal',.01)
tc=bpy.data.curves.new('House_Number','FONT'); tc.body='1080'; tc.size=.75*S; tc.extrude=.03*S; tc.align_x='CENTER'; tc.materials.append(M['brass']); to=bpy.data.objects.new('House_Number',tc); to.location=(13.3*S,-.04*S,2.63*S); to.rotation_euler.x=math.pi/2; COL['05_ELEVATION'].objects.link(to)
for x,y in((.45,-.02),(11.6,-.02)): P('Wall_Lamp',x-.12,y-.2,7.2,x+.12,y,8.6,'metal',.02); P('Wall_Lamp_Glow',x-.08,y-.17,7.17,x+.08,y-.03,7.2,'lamp',0); P('Wall_Lamp_Glow',x-.08,y-.17,8.6,x+.08,y-.03,8.63,'lamp',0)
CUR[1]='03_ROOF'; lathe('Water_Tank',6,24,12,[(1.9,0),(2,.1),(2,3.8),(1.7,4.3),(.6,4.7),(.6,5)],'tank'); 
# ================= FURNITURE (local frame: front faces -y, origin at footprint centre)
def sofa(w,d,n,mat='sofa'):
    a=.5; P('Base',-w/2+.05,-d/2+.1,.35,w/2-.05,d/2-.05,.95,mat,.06); 
    for s in(-1,1): P('Arm',s*w/2,-d/2+.05,.35,s*(w/2-a),d/2,1.95,mat,.12,4)
    P('Back',-w/2,d/2-.55,.35,w/2,d/2,2.45,mat,.14,4); iw=(w-2*a)/n
    for i in range(n):
        x=-w/2+a+i*iw; soft('Seat_Cushion',x+.02,-d/2,.9,x+iw-.02,d/2-.55,1.5,mat,.25,8); soft('Back_Cushion',x+.04,d/2-1.15,1.35,x+iw-.04,d/2-.4,2.75,mat,.2,5,rot=(-.14,0,0))
    for x in(-w/2+.3,w/2-.3):
        for y in(-d/2+.3,d/2-.3): P('Leg',x-.06,y-.06,0,x+.06,y+.06,.36,'metal',.01)
    if n>1:
        for s,m in((-1,'cushion_rust'),(1,'cushion_cream')): soft('Throw_Pillow',s*(w/2-a-.75)-.65,d/2-1.55,1.45,s*(w/2-a-.75)+.65,d/2-1.1,2.7,m,.0,3.2,rot=(-.35,s*.12,0))
def plant(h=3.2,r=.9,n=420,mat='leaf_dark'): lathe('Pot',0,0,0,[(.38,0),(.5,1.1),(.44,1.1),(.42,.95)],'pot'); foliage('Plant',(0,0,h*.72),(r,r,h*.42),n,.42,mat,CUR[1],CUR[0]); tube('Stem',[(0,0,.9),(0,0,h*.8)],.05,'bark')
def foliage(n,c,rad,num,ls,mat,cc,parent=None,shell=.55):
    """merged mesh of many folded leaves inside an ellipsoid"""
    p=rng.normal(size=(num,3)); p/=np.linalg.norm(p,axis=1)[:,None]; q=p*(shell+(1-shell)*rng.random((num,1))**.6)*(1+.16*np.sin(p[:,:1]*7+p[:,1:2]*5)); q=q*np.array(rad)+np.array(c)
    a=p+rng.normal(size=(num,3))*.7; a/=np.linalg.norm(a,axis=1)[:,None]; t=np.cross(a,rng.normal(size=(num,3))); t/=np.linalg.norm(t,axis=1)[:,None]; l=ls*(.6+.7*rng.random((num,1)))
    up=np.cross(a,t); v=np.stack([q,q+a*l*.5+t*l*.24+up*l*.05,q+a*l,q+a*l*.5-t*l*.24+up*l*.05],1).reshape(-1,3)*S
    f=[(4*i,4*i+1,4*i+2,4*i+3) for i in range(num)]; return obj(n,v.tolist(),f,mat,cc,parent=parent)
def cab(x0,x1,d0,d1,z0,z1,n,mat='lacquer',rows=1,handle=True):
    P('Carcass',x0,d0+.07,z0,x1,d1,z1,'graphite',0); w=(x1-x0)/n; h=(z1-z0)/rows
    for i in range(n):
        for j in range(rows): P('Front',x0+i*w+.015,d0,z0+j*h+.015,x0+(i+1)*w-.015,d0+.07,z0+(j+1)*h-.015,mat,.008)
        if handle:
            for j in range(rows): P('Pull',x0+(i+.5)*w-.3,d0-.06,z0+(j+1)*h-.16,x0+(i+.5)*w+.3,d0-.02,z0+(j+1)*h-.11,'brass',.01)
def F(kind,w,d,room):
    a,b=w/2,d/2; zf=F0
    if kind=='sofa3': sofa(w,d,3)
    elif kind=='sofa2': sofa(w,d,2,'sofa')
    elif kind=='armchair': sofa(w,d,1,'sofa_dark')
    elif kind=='ctable':
        P('Top',-a,-b,1.2,a,b,1.32,'marble',.04,3); P('Shelf',-a+.15,-b+.15,.35,a-.15,b-.15,.42,'walnut',.02)
        for x in(-a+.12,a-.12):
            for y in(-b+.12,b-.12): P('Leg',x-.05,y-.05,0,x+.05,y+.05,1.2,'brass',.01)
        lathe('Vase',.3,.2,1.32,[(.1,0),(.2,.2),(.17,.5),(.08,.65),(.1,.72)],'ceramic'); P('Books',-.7,-.3,1.32,0,.2,1.5,'cushion_rust',.02)
    elif kind in('tv','console'):
        P('Unit',-a,-b,.45,a,b,1.45,'walnut',.02); cab(-a+.05,a-.05,-b-.02,b-.1,.5,1.4,3,'lacquer',1,False)
        if kind=='tv':
            for i in range(int(w/.3)): P('Panel_Slat',-a+i*.3+.04,b-.12,1.45,-a+i*.3+.24,b,8,'oak',.01)
            P('TV',-1.9,b-.24,2.6,1.9,b-.13,4.75,'black_glass',.02); P('TV_Screen',-1.86,b-.245,2.64,1.86,b-.238,4.71,'screen',0); lathe('Vase',-a+.35,-.1,1.45,[(.08,0),(.18,.25),(.06,.7),(.08,.75)],'ceramic')
        else: P('Art_Frame',-1.2,b-.08,3,1.2,b-.01,6,'brass',.01); P('Art',-1.13,b-.1,3.07,1.13,b-.075,5.93,'art',0); lathe('Lamp_Base',a-.45,0,1.45,[(.18,0),(.08,.1),(.06,.9)],'brass'); lathe('Lamp_Shade',a-.45,0,2.25,[(.36,0),(.28,.65)],'lamp')
    elif kind=='bed':
        P('Platform',-a,-b,.3,a,b-.25,.85,'walnut',.03); P('Mattress',-a+.1,-b+.08,.85,a-.1,b-.28,1.65,'linen_white',.14,4)
        for i in range(4): x=-a+i*w/4; P('Headboard',x+.01,b-.28,.3,x+w/4-.01,b,4,'headboard',.08,3)
        dv='duvet_grey' if room.endswith('1') else 'duvet_sand'; soft('Duvet',-a-.08,-b-.06,1.0,a+.08,b-2.3,1.98,dv,.09,9,.03); soft('Duvet_Fold',-a-.07,b-2.75,1.55,a+.07,b-2.0,2.03,'linen_white',.1,8,.012)
        for s in(-1,1): soft('Pillow',s*a*.5-1.05,b-1.75,1.6,s*a*.5+1.05,b-.35,2.3,'linen_white',.45,3.4,rot=(.25,0,0)); soft('Pillow_Front',s*a*.45-.8,b-2.1,1.75,s*a*.45+.8,b-1.2,2.35,'cushion_rust' if room.endswith('2') else 'sofa_dark',.4,3.4,rot=(.45,0,0))
        P('Rug',-a-.6,-b-.85 if False else -b,.02,a+.6 if False else a,b-2,.06,'rug',0)
    elif kind=='night': P('Cabinet',-a,-b,.4,a,b,1.7,'walnut',.02); P('Drawer',-a+.04,-b-.02,.85,a-.04,-b+.02,1.6,'lacquer',.01); lathe('Lamp_Base',0,.1,1.7,[(.2,0),(.06,.06),(.05,.6)],'brass'); lathe('Lamp_Shade',0,.1,2.25,[(.33,0),(.24,.55)],'lamp')
    elif kind=='wardrobe':
        P('Carcass',-a,-b+.1,0,a,b,7.4,'oak',.01); n=max(2,round(w/1.7)); 
        for i in range(n): x=-a+i*w/n; P('Door',x+.012,-b,.2,x+w/n-.012,-b+.1,7.38,'mirror' if i==n//2 else 'oak',.01); P('Handle',x+w/n-.14,-b-.05,2.8,x+w/n-.09,-b,4.6,'brass',.01)
    elif kind=='dresser': P('Carcass',-a,-b+.07,.4,a,b,2.6,'walnut',.02); cab(-a+.03,a-.03,-b,b-.1,.45,2.55,2,'lacquer',3); lathe('Vase',a-.5,0,2.6,[(.1,0),(.2,.25),(.08,.6),(.1,.7)],'ceramic'); P('Mirror',-1,b-.06,3.2,1,b-.02,6,'mirror',0); P('Mirror_Frame',-1.06,b-.05,3.14,1.06,b-.01,6.06,'brass',.01)
    elif kind=='linen': cab(-a,a,-b,b,.1,7.4,3,'oak',2)
    elif kind=='chair':
        soft('Seat',-a+.02,-.95,1.35,a-.02,b-.02,1.68,'sofa_dark',.2,7); soft('Backrest',-a+.05,b-.22,1.6,a-.05,b,2.9,'sofa_dark',.1,6,rot=(-.1,0,0)); [P('Leg',s*(a-.12)-.04,y,0,s*(a-.12)+.04,y+.08,1.45,'walnut',.01) for s in(-1,1) for y in(-.85,b-.2)]
    elif kind=='washer': P('Body',-a,-b+.05,.05,a,b,2.8,'lacquer',.05); o=lathe('Door',0,0,0,[(.62,0),(.62,.08),(.45,.1)],'graphite'); o.rotation_euler.x=math.pi/2; o.location=(0,(-b+.05)*S,1.45*S); P('Panel',-a+.1,-b+.03,2.4,a-.1,-b+.06,2.7,'graphite',.01)
    elif kind=='dining': P('Table_Top',-a,-b,2.38,a,b,2.5,'walnut',.03,3); [P('Table_Leg',s*(a-.2)-.09,q*(b-.2)-.09,0,s*(a-.2)+.09,q*(b-.2)+.09,2.38,'metal',.02) for s in(-1,1) for q in(-1,1)]; lathe('Fruit_Bowl',0,.1,2.5,[(.15,0),(.42,.22),(.38,.22),(.12,.05)],'ceramic'); P('Open_Shelf',-a+.1,b-.8,5.2,a,b,5.3,'walnut',.01); P('Open_Shelf',-a+.1,b-.8,6.3,a,b,6.4,'walnut',.01); [lathe('Jar',x,b-.4,5.3,[(.13,0),(.16,.1),(.14,.45)],m) for x,m in((-1.2,'ceramic'),(-.8,'pot'),(-.3,'brass'),(.4,'ceramic'),(.9,'pot'))]
    elif kind=='fridge': P('Body',-a,-b+.12,.1,a,b,6.6,'graphite',.03); P('Door_L',-a,-b,.12,-.01,-b+.12,6.6,'steel',.03); P('Door_R',.01,-b,.12,a,-b+.12,6.6,'steel',.03); [P('Grip',s*.12-.03,-b-.12,2.4,s*.12+.03,-b-.06,5,'metal',.02) for s in(-1,1)]
    elif kind in('counter_r','counter_b'):
        if kind=='counter_r': cab(-a,a,-b+.08,b,.3,2.85,2,'lacquer',2); P('Worktop',-a,-b,2.85,a,b,3.0,'quartz',.015); P('Hob',a-1.95-1.6,-.65,3.0,a-2.0,.65,3.03,'black_glass',.01); cab(-a,a,b-1.15,b,5,7.6,2,'oak',1,False); P('Hood_Glow',-a+.2,b-.6,4.97,a-.2,b-.5,5.0,'lamp',0); [lathe('Burner',a-2.35-i*.75,j*.33,3.03,[(.24,0),(.2,.03)],'metal') for i in(0,1) for j in(-1,1)]
        else: cab(-a,a,-b+.08,b,.3,2.85,1,'lacquer',1); P('Worktop',-a,-b,2.85,a,b,3.0,'quartz',.015); P('Sink',-a+.2,-.55,2.99,a-.15,.45,3.02,'steel',.02); P('Sink_Bowl',-a+.3,-.45,3.0,a-.25,.35,3.025,'graphite',.01); tube('Tap',[(0,.62,3),(0,.62,4),(0,.5,4.15),(0,.1,4.15),(0,.05,3.95)],.04,'chrome')
        P('Kick',-a+.02,-b+.25,0,a-.02,b,.3,'metal',0)
    elif kind=='wc': P('Cistern',-.62,b-.55,1.2,.62,b-.02,2.65,'ceramic',.1,4); lathe('Bowl',0,-.25,0,[(.5,0),(.48,.3),(.62,.9),(.72,1.28),(.72,1.35)],'ceramic',.9,1.15); lathe('Seat',0,-.25,1.35,[(.72,0),(.7,.1)],'ceramic',.9,1.15); P('Flush',-.15,b-.4,2.65,.15,b-.2,2.68,'chrome',.01)
    elif kind=='basin': cab(-a,a,-b,b,.8,2.5,1,'oak',2); P('Slab',-a,-b-.02,2.5,a,b,2.62,'quartz',.02); lathe('Basin',0,-.1,2.62,[(.3,0),(.5,.32),(.54,.36),(.48,.36),(.28,.06)],'ceramic'); tube('Tap',[(0,b-.15,2.62),(0,b-.15,3.4),(0,b-.55,3.4),(0,b-.58,3.3)],.035,'chrome'); P('Mirror',-a+.05,b-.06,3.7,a-.05,b-.02,6.3,'mirror',0); P('Mirror_Glow',-a,b-.03,3.65,a,b-.01,6.35,'lamp',0)
    elif kind=='shower': P('Tray',-a+.05,-b+.05,.02,a-.05,b-.05,.08,'wall_tile',.01); P('Screen',-a+.05,-b,.05,a*.15,-b+.04,6.6,'glass',0); P('Screen_Rail',-a+.05,-b-.02,6.6,a*.15,-b+.06,6.66,'metal',0); tube('Shower_Pipe',[(-a*.35,b-.12,3.4),(-a*.35,b-.12,6.9),(-a*.35,b-1,6.9),(-a*.35,b-1,6.8)],.04,'chrome'); lathe('Rain_Head',-a*.35,b-1,6.7,[(.38,0),(.38,.05),(.06,.1)],'chrome'); P('Mixer',-a*.35-.2,b-.16,3.3,-a*.35+.2,b-.04,3.5,'chrome',.03)
ANG={'S':0,'E':90,'N':180,'W':-90}
for i,(r_,k_,x0,y0,x1,y1,f) in enumerate(FURN):
    dx,dy=x1-x0,y1-y0; w,d=(dx,dy) if f in'NS' else (dy,dx); group(f'{r_.title().replace(" ","_")}__{k_}_{i}',(x0+x1)/2,(y0+y1)/2,(F0+.02) if r_!='REAR YARD' else .5,ANG[f]); F(k_,w,d,r_)
CUR[0]=None
def rug(n,x0,y0,x1,y1,m): boxmesh(n,[(x0,y0,F0,x1,y1,F0+.05)],m,'06_FURNITURE',.02)
rug('Rug_Drawing',21.9,4.6,28,10.9,'rug_dark'); rug('Rug_Lounge',17,14.4,22.8,19.6,'rug'); rug('Rug_Bed1',5.5,25.4,9.4,31.6,'rug'); rug('Rug_Bed2',21,25.5,24.6,31.7,'rug_dark')
def curtain(n,x0,x1,y,z0,z1):
    k=int((x1-x0)*16); vs=[]; 
    for z in(z0,z1): vs+=[((x0+(x1-x0)*i/k)*S,(y+.09*math.sin(i*1.05)+.03*math.sin(i*.37))*S,z*S) for i in range(k+1)]
    obj(n,vs,[(i,i+1,i+k+2,i+k+1) for i in range(k)],'curtain','06_FURNITURE',True)
for n,a,b_,y,z in(('W2',21.9,29.1,3.98,.05),('W3',2.3,8.7,32.02,.05),('W5',20.7,27.6,32.02,.05)):
    curtain(f'Curtain_{n}_L',a,a+1.1,y,F0+z,F0+9.2); curtain(f'Curtain_{n}_R',b_-1.1,b_,y,F0+z,F0+9.2); tube(f'Curtain_{n}_Rod',[(a-.1,y,F0+9.25),(b_+.1,y,F0+9.25)],.05,'metal','06_FURNITURE')
for n,x,y,h in(('Lounge',23.6,21.15,3.6),('Drawing',21.35,3.0+1.35,0)):
    if h: group('Plant_'+n,x,y,F0,0); plant(h,.75)
group('Bed_Art_1',.8,28.5,F0,90); P('Frame',-1.4,-.06,4.8,1.4,0,6.9,'metal',.01); P('Canvas',-1.32,-.075,4.88,1.32,-.05,6.82,'art',0)
group('Bed_Art_2',29.2,28.6,F0,-90); P('Frame',-1.4,-.06,4.8,1.4,0,6.9,'metal',.01); P('Canvas',-1.32,-.075,4.88,1.32,-.05,6.82,'art',0)
group('Sofa_Art',24.0,13.27,F0,0); P('Frame',-1.6,-.06,3.6,1.6,0,6,'brass',.01); P('Canvas',-1.52,-.075,3.68,1.52,-.05,5.92,'art',0); CUR[0]=None
# ceiling fittings live with the roof so the top view stays open
CUR[1]='03_ROOF'; CEIL=[(23.7,8.5,'drawing'),(18.8,17.4,'lounge'),(14.2,27.3,'kitchen'),(6,27.5,'bed1'),(24,27.5,'bed2'),(4,20,'bath1'),(27,19,'bath2'),(9.7,20,'dress'),(14.9,8,'stair')]
for x,y,n in CEIL:
    z=T if n!='stair' else MT; lathe('Ceiling_Ring_'+n,x,y,z-.22,[(.62,0),(.65,.1),(.65,.22)],'white'); lathe('Ceiling_Light_'+n,x,y,z-.26,[(.55,0),(.57,.05)],'lamp')
for y in(23.3,25): tube('Pendant_Cord',[(17.2,y,T),(17.2,y,F0+6.3)],.015,'metal'); lathe('Pendant',17.2,y,F0+5.6,[(.32,0),(.26,.35),(.06,.7)],'brass'); lathe('Pendant_Bulb',17.2,y,F0+5.62,[(.22,0),(.2,.05)],'lamp')
# ================= CAR  (lofted sedan, nose towards the gate)
def car(x0,y0,x1,y1):
    L=y1-y0; W2=(x1-x0)/2; group('Car',(x0+x1)/2,y0,POR,0,'08_CAR')
    ts=[0,.012,.04,.10,.2,.3,.4,.5,.6,.7,.8,.9,.96,.988,1]
    top=np.interp(ts,[0,.012,.04,.10,.2,.3,.8,.9,.96,.988,1],[1.7,2.0,2.3,2.55,2.75,2.95,3.12,3.12,3.05,2.9,2.4]); bot=np.interp(ts,[0,.04,.1,.9,.96,1],[1.0,.72,.6,.6,.75,1.1]); hw=np.interp(ts,[0,.012,.04,.1,.25,.8,.96,.988,1],[.70,.80,.89,.96,1,1,.92,.86,.76])*W2
    def loft(n,ts,top,bot,hw,e,mat,sh=None):
        K=28; vs=[]
        for i,(t,tp,bt,h) in enumerate(zip(ts,top,bot,hw)):
            for j in range(K):
                a=2*math.pi*j/K; c,s=math.cos(a),math.sin(a); u=math.copysign(abs(c)**(2/e),c); v=math.copysign(abs(s)**(2/e),s); ww=h*(1-(sh*max(0,(v+1)/2) if sh else .07*max(0,v)))
                vs.append((u*ww*S,t*L*S,((tp+bt)/2+v*(tp-bt)/2)*S))
        fs=[(i*K+j,i*K+(j+1)%K,(i+1)*K+(j+1)%K,(i+1)*K+j) for i in range(len(ts)-1) for j in range(K)]+[tuple(range(K))[::-1],tuple(range((len(ts)-1)*K,len(ts)*K))]
        o=obj(n,vs,fs,mat,'08_CAR',True,CUR[0]); m=o.modifiers.new('Subd','SUBSURF'); m.levels=1; m.render_levels=2; return o
    body=loft('Car_Body',ts,top,bot,hw,5,'paint')
    g=[.24,.30,.36,.43,.52,.62,.72,.80,.87]; gt=[2.9,3.45,3.95,4.35,4.5,4.48,4.25,3.8,3.1]; loft('Car_Glasshouse',g,gt,[2.5]*9,[W2*.86,W2*.88,W2*.89,W2*.9,W2*.9,W2*.9,W2*.89,W2*.86,W2*.82],5,'black_glass',.24)
    pass
    for s in(-1,1):
        for t in(.175,.80):
            y=t*L; x=s*(W2-.33)
            for n,R_,w_,m in(('Arch',1.2,.345,'rubber'),('Tyre',1.06,.40,'rubber'),('Rim',.72,.415,'steel'),('Hub',.18,.43,'metal')):
                o=lathe('Car_'+n,0,0,0,[(R_*.96,-w_),(R_,-w_*.8),(R_,w_*.8),(R_*.96,w_)],m); o.rotation_euler=(0,math.pi/2,0); o.location=(x*S,y*S,1.06*S)
            for k_ in range(10):
                a=k_*math.pi/5; o=P('Car_Spoke_Gap',-.05,-.1,-.23,.05,.1,.23,'rubber',.02); o.location=((x+s*.40)*S,(y+.45*math.cos(a))*S,(1.06+.45*math.sin(a))*S); o.rotation_euler=(a-math.pi/2,0,0)
        P('Car_Headlamp',s*(W2*.42),.03,1.95,s*(W2*.80),.75,2.25,'headlamp',.06,3); P('Car_Taillamp',s*(W2*.35),L-.5,2.4,s*(W2*.82),L-.02,2.7,'taillamp',.05,3); P('Car_Mirror',s*(W2-.22),.35*L,2.95,s*(W2+.25),.35*L+.32,3.3,'paint',.1,3)
        for t in(.47,.63): P('Car_Handle',s*(W2-.03),t*L,2.6,s*(W2+.03),t*L+.4,2.68,'chrome',.02)
    P('Car_Grille',-W2*.40,-.015,1.55,W2*.40,.3,2.0,'metal',.05); P('Car_Lower_Intake',-W2*.55,-.01,.95,W2*.55,.3,1.3,'metal',.05); P('Car_Plate',-.6,-.03,1.35,.6,.1,1.6,'line_paint',.01); CUR[0]=None
car(*CAR)
# ================= LANDSCAPE + STREET
c='07_LANDSCAPE'; CUR[1]=c
def hedge(n,x0,x1,y,z,r,h,num,mat='leaf_dark'):
    k=max(1,int((x1-x0)/(r*1.25)))
    for i in range(k+1): foliage(f'{n}_{i}',(x0+(x1-x0)*i/max(k,1),y,z+h*.5),(r,r*.62,h*.55),num,.24,mat,c,shell=.7)
hedge('Hedge_Front_L',12.5,16.4,.87,.55,.55,1.9,900); 
for i,x in enumerate((22.6,24.2,25.8,27.4,28.8)): foliage(f'Planter_Shrub_{i}',(x,1.7,1.35),(.75,.65,.85),1500,.26,'leaf_dark' if i%2 else 'leaf',c,shell=.6); foliage(f'Planter_Flower_{i}',(x,1.6,1.5),(.78,.68,.85),70,.2,'flower',c,shell=.97)
for x,y in((.95+.6,.0),):pass
# grass tuft patch, instanced
def tuft(n,num,sz,h):
    p=rng.random((num,2))*sz-sz/2; a=rng.random(num)*6.283; l=h*(.5+.7*rng.random(num)); le=rng.normal(size=(num,2))*h*.35; w=.022
    b0=np.c_[p[:,0]-np.cos(a)*w,p[:,1]-np.sin(a)*w,np.zeros(num)]; b1=np.c_[p[:,0]+np.cos(a)*w,p[:,1]+np.sin(a)*w,np.zeros(num)]; m=np.c_[p+le*.35,l*.6]; t=np.c_[p+le,l]
    me=bpy.data.meshes.new(n); me.from_pydata((np.stack([b0,b1,m+[w*.7,0,0],t,m-[w*.7,0,0]],1).reshape(-1,3)*S).tolist(),[],[tuple(5*i+j for j in range(5)) for i in range(num)]); me.materials.append(M['grass']); return me
TU=[tuft(f'Grass_Patch_{i}',2600,2.1,.22) for i in range(3)]
def lawn(n,x0,y0,x1,y1,z):
    for i in range(round((x1-x0)/2)):
        for j in range(max(1,round((y1-y0)/2))):
            o=bpy.data.objects.new(n,random.choice(TU)); o.location=((x0+1+2*i)*S,(y0+1+2*j)*S,z*S); o.rotation_euler.z=random.randint(0,3)*math.pi/2; COL[c].objects.link(o)
cx='09_CONTEXT'
boxmesh('Ground',[(-900,-600,-1,900,900,-.12)],'turf',cx); boxmesh('Road',[(-900,-29,-.6,900,-6.6,-.08)],'asphalt',cx); boxmesh('Kerb',[(-900,-6.6,-.6,.5,-6.1,.18),(11.6,-6.6,-.6,18.3,-6.1,.18),(21.9,-6.6,-.6,900,-6.1,.18),(-900,-29.5,-.6,900,-29,.18)],'white',cx); boxmesh('Footpath',[(-900,-6.1,-.6,900,-2.9,.06),(-900,-34,-.6,900,-29.5,.06)],'kerb_paver',cx)
boxmesh('Drive_Ramp',[(.5,-6.6,-.5,11.6,0,.08),(18.3,-6.6,-.5,21.9,0,.08)],'paver',cx); boxmesh('Verge',[(-900,-2.9,-.6,.5,0,.03),(11.6,-2.9,-.6,18.3,0,.03),(21.9,-2.9,-.6,900,0,.03)],'turf',cx)
boxmesh('Road_Dashes',[(x,-18,-.08,x+6,-17.6,-.07) for x in range(-150,180,16)],'line_paint',cx)
for a,b_ in((-24,0),(11.8,18),(22,54)): c='09_CONTEXT'; lawn('Verge_Grass',a,-2.6,b_,-.4,.03)
for n,x0,x1 in(('L',-34,-.25),('R',30.25,64)):
    boxmesh('Neighbour_Wall_'+n,[(x0,-.0,0,x1,.6,5.5)],'neigh',cx,.03); boxmesh('Neighbour_Cope_'+n,[(x0,-.1,5.5,x1,.7,5.75)],'neigh2',cx,.03)
    a,b_=(x0+3,x1-5) if n=='L' else (x0+5,x1-3); boxmesh('Neighbour_House_'+n,[(a,14,0,b_,40,12.5 if n=='L' else 11.5)],'neigh',cx,.05); boxmesh('Neighbour_Roof_'+n,[(a-1,13,12.5 if n=='L' else 11.5,b_+1,41,13.6 if n=='L' else 12.6)],'neigh2',cx,.05); boxmesh('Neighbour_Win_'+n,[(a+3,13.9,4,a+9,14.05,9),(b_-9,13.9,4,b_-3,14.05,9)],'black_glass',cx)
def tree(n,h,r,num,ell,mat):
    """returns a collection used as an instance"""
    cc=bpy.data.collections.new(n); COL[n]=cc; CUR[0]=None; CUR[1]=n
    tube(n+'_Trunk',[(0,0,0),(.1,.05,h*.3),(-.05,.1,h*.55)],.055*h**.72,'bark'); br=9
    for i in range(br):
        a=i*2.4; z=h*(.32+.35*i/br); q=(math.cos(a)*r*.62,math.sin(a)*r*.62,z+h*.2); tube(n+'_Branch',[(0,0,z*.92),(q[0]*.5,q[1]*.5,z+h*.07),q],.018*h**.7,'bark'); foliage(n+'_Crown',(q[0],q[1],q[2]+h*.03),(r*.52,r*.52,h*ell),num//11,.5,mat,n,shell=.25)
    foliage(n+'_Crown',(0,0,h*.80),(r*.7,r*.7,h*ell*1.25),num//5,.5,mat,n,shell=.25); return cc
T1=tree('Tree_A',22,8,26000,.15,'leaf'); T2=tree('Tree_B',30,6.5,26000,.17,'leaf_dark')
def put(t,x,y,s,a):
    o=bpy.data.objects.new('Tree',None); o.instance_type='COLLECTION'; o.instance_collection=t; o.location=(x*S,y*S,0); o.scale=(s,s,s); o.rotation_euler.z=a; COL[cx].objects.link(o)
put(T1,-16,-1.5,.72,.3); put(T1,47,-1.5,.78,2.)
for i in range(40): x=-200+i*11+random.uniform(-3,3); put(random.choice((T1,T2)),x,64+random.uniform(-6,34),random.uniform(.9,1.45),random.random()*6)
for x,y in((-44,24),(-52,4),(76,26),(84,6),(-70,40),(100,44)): put(T2,x,y,1.1,x)
CUR[0]=None
# ================= LIGHTS
def lamp(n,ty,x,y,z,e,c_,rot=(0,0,0),color=(1,.70,.42),**p):
    l=bpy.data.lights.new(n,ty); l.energy=e; l.color=color
    for k_,v in p.items(): setattr(l,k_,v)
    o=bpy.data.objects.new(n,l); o.location=(x*S,y*S,z*S); o.rotation_euler=rot; COL[c_].objects.link(o); return o
COL['11_LIGHTS_NIGHT']=bpy.data.collections.new('11_LIGHTS_NIGHT'); COL['12_SUN']=bpy.data.collections.new('12_SUN'); COL['13_LIGHTS_INTERIOR']=bpy.data.collections.new('13_LIGHTS_INTERIOR'); bpy.data.collections.remove(COL.pop('10_LIGHTS_ALWAYS'))
ln='11_LIGHTS_NIGHT'
for i,(x,y,z) in enumerate(dl): lamp(f'Down_{i}','SPOT',x,y,z-.1,26 if y<3 else 20,ln,spot_size=1.75,spot_blend=.8,shadow_soft_size=.04)
E_={'drawing':75,'lounge':65,'kitchen':55,'bed1':45,'bed2':45,'bath1':25,'bath2':25,'dress':18,'stair':80}
for x,y,n in CEIL: lamp('Room_'+n,'AREA',x,y,(T if n!='stair' else MT)-.35,E_[n],'13_LIGHTS_INTERIOR',shape='DISK',size=.42,color=(1,.90,.78))
up=math.pi
for i,(x,y) in enumerate(((23.4,2.4),(26.6,2.4),(29,2.2))): lamp(f'Garden_Up_{i}','SPOT',x,y-.9,.75,7,ln,rot=(up-.25,0,0),spot_size=1.2,spot_blend=.9,shadow_soft_size=.03)
for i,x in enumerate((12.2,17.3)): lamp(f'Tower_Graze_{i}','SPOT',x,2.35,.7,26,ln,rot=(up,0,0),spot_size=.9,spot_blend=.8,shadow_soft_size=.02)
for i,(x,z,a) in enumerate(((.45,7.1,0),(.45,8.7,up),(11.6,7.1,0),(11.6,8.7,up))): lamp(f'Wall_Lamp_{i}','SPOT',x,-.14,z,16,ln,rot=(a,0,0),spot_size=1.5,spot_blend=.7,shadow_soft_size=.02)
for i,x in enumerate((-30,62)): lamp(f'Street_Light_{i}','SPOT',x,-30,26,420,ln,spot_size=2.4,spot_blend=.9,shadow_soft_size=.2,color=(1,.80,.58))
lamp('Moon_Fill','SUN',0,0,60,.05,ln,rot=(.7,-.5,0),color=(.55,.68,1),angle=.2)
sun=lamp('Sun','SUN',0,0,80,4.2,'12_SUN',color=(1,.93,.82),angle=.012); sun.rotation_euler=Vector((-14,-22,17)).to_track_quat('Z','Y').to_euler()
# ================= WORLDS
def world(n): w=bpy.data.worlds.new(n); w.use_nodes=True; return w,w.node_tree,next(x for x in w.node_tree.nodes if x.type=='BACKGROUND')
WD,t,bg=world('World_Day'); sk=t.nodes.new('ShaderNodeTexSky'); sk.sky_type='MULTIPLE_SCATTERING'; sk.sun_disc=False; sk.sun_elevation=math.radians(38); sk.sun_rotation=math.radians(212); sk.air_density=1.; sk.aerosol_density=.7
tc_=t.nodes.new('ShaderNodeTexCoord'); mp=t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1,1,3.2); nz=t.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=2.1; nz.inputs['Detail'].default_value=9; nz.inputs['Roughness'].default_value=.58; rp=t.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position=.50; rp.color_ramp.elements[1].position=.74; rp.color_ramp.elements[1].color=(.75,.75,.75,1)
mx=t.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; L_=t.links.new; L_(tc_.outputs['Generated'],mp.inputs[0]); L_(mp.outputs[0],nz.inputs['Vector']); L_(nz.outputs[0],rp.inputs[0]); L_(rp.outputs[0],mx.inputs[0]); L_(sk.outputs[0],mx.inputs[6]); mx.inputs[7].default_value=(8.,8.2,8.6,1); L_(mx.outputs[2],bg.inputs[0]); bg.inputs[1].default_value=.13
WN,t,bg=world('World_Night'); tc_=t.nodes.new('ShaderNodeTexCoord'); sp=t.nodes.new('ShaderNodeSeparateXYZ'); rp=t.nodes.new('ShaderNodeValToRGB'); e=rp.color_ramp.elements; e[0].position=0; e[0].color=(.085,.075,.10,1); e[1].position=.55; e[1].color=(.006,.012,.036,1); q=e.new(.12); q.color=(.035,.050,.105,1); t.links.new(tc_.outputs['Generated'],sp.inputs[0]); t.links.new(sp.outputs[2],rp.inputs[0]); t.links.new(rp.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=1.5
WT=bpy.data.worlds.new('World_Plan'); WT.use_nodes=True; bg=next(x for x in WT.node_tree.nodes if x.type=='BACKGROUND'); bg.inputs[0].default_value=(.93,.95,1,1); bg.inputs[1].default_value=.75
# ================= SCENES + CAMERAS
def setup(s,w,exp,look='AgX - Medium High Contrast'):
    s.world=w; s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.samples=160; s.cycles.use_adaptive_sampling=True; s.cycles.adaptive_threshold=.02; s.cycles.use_denoising=True; s.cycles.denoiser='OPENIMAGEDENOISE'; s.cycles.max_bounces=8; s.cycles.transparent_max_bounces=16; s.cycles.sample_clamp_indirect=6; s.cycles.caustics_reflective=False; s.cycles.caustics_refractive=False
    s.render.resolution_x=1920; s.render.resolution_y=1080; s.view_settings.view_transform='AgX'; s.view_settings.look=look; s.view_settings.exposure=exp; s.unit_settings.system='IMPERIAL'; s.unit_settings.length_unit='FEET'; s.render.image_settings.file_format='PNG'
night=bpy.data.scenes.new('NIGHT'); plan3=bpy.data.scenes.new('TOP_VIEW')
for n in('12_SUN',): sc.collection.children.link(COL[n])
sc.collection.children.link(COL['13_LIGHTS_INTERIOR'])
common=[n for n in COL if n[:2] in('01','02','03','04','05','06','07','08','09')]
for n in common+['11_LIGHTS_NIGHT','13_LIGHTS_INTERIOR']: night.collection.children.link(COL[n])
setup(sc,WD,0.); setup(night,WN,.85,'AgX - Base Contrast'); setup(plan3,WT,.1)
# cut-away copy of walls, doors and windows at 5'-6" for the furnished top view
cut=bpy.data.collections.new('14_PLAN_CUTAWAY'); COL['14_PLAN_CUTAWAY']=cut; plan3.collection.children.link(cut); import bmesh
dg=bpy.context.evaluated_depsgraph_get(); zc=(F0+5.5)*S; N('cut_face',Base_Color=(.07,.075,.085),Roughness=.6)
for cn in('01_SITE','02_WALLS','04_DOORS_WINDOWS','05_ELEVATION','06_FURNITURE'):
    for o in COL[cn].objects:
        if o.type not in('MESH','CURVE','FONT') : continue
        ev=o.evaluated_get(dg); mw=o.matrix_world.copy() if o.parent is None else o.parent.matrix_world@o.matrix_parent_inverse@o.matrix_basis
        me=bpy.data.meshes.new_from_object(ev,depsgraph=dg); me.transform(ev.matrix_world); zs=[v.co.z for v in me.vertices]
        if not zs or min(zs)>=zc-.01: bpy.data.meshes.remove(me); continue
        if max(zs)>zc:
            bm=bmesh.new(); bm.from_mesh(me); 
            if len(me.materials)==1: me.materials.append(M['cut_face'] if o.name.startswith('Wall_') else me.materials[0])
            rb=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,zc),plane_no=(0,0,1),clear_outer=True); ed=[g for g in rb['geom_cut'] if isinstance(g,bmesh.types.BMEdge)]
            r_=bmesh.ops.holes_fill(bm,edges=ed,sides=0) if ed else {'faces':[]}
            for f in r_['faces']: f.material_index=1
            bm.to_mesh(me); bm.free()
        q=bpy.data.objects.new('Cut_'+o.name,me); cut.objects.link(q)
for n in('07_LANDSCAPE','08_CAR'): plan3.collection.children.link(COL[n])
pg=bpy.data.collections.new('15_PLAN_GROUND'); COL['15_PLAN_GROUND']=pg; plan3.collection.children.link(pg); N('plan_bg',Base_Color=(.60,.60,.58),Roughness=.9); boxmesh('Plan_Ground',[(-80,-80,-1,110,110,-.1)],'plan_bg','15_PLAN_GROUND')
CUR[1]='15_PLAN_GROUND'; s2=lamp('Plan_Sun','SUN',0,0,80,2.6,'15_PLAN_GROUND',color=(1,.96,.9),angle=.06); s2.rotation_euler=Vector((-10,16,30)).to_track_quat('Z','Y').to_euler()
def cam(s,n,p,t,lens,level=True,res=(1920,1080)):
    cd=bpy.data.cameras.new(n); cd.lens=lens; cd.clip_end=400; cd.clip_start=.05; o=bpy.data.objects.new(n,cd); o.location=[v*S for v in p]; s.collection.objects.link(o); d=Vector(t)-Vector(p)
    if level: o.rotation_euler=(math.pi/2,0,math.atan2(-d.x,d.y)); cd.shift_y=d.z/math.hypot(d.x,d.y)*lens/36*(1 if res[0]>=res[1] else res[0]/res[1])
    else: o.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    o['res']=list(res); s.camera=o; return o
for s in(sc,night):
    x='' if s is sc else 'N_'
    cam(s,x+'CAM_Aerial',(-22,-34,34),(15,13,5),30,False); cam(s,x+'CAM_Lounge',(12.3,21.4,6.4),(21,16.2,4.6),17); cam(s,x+'CAM_Drawing',(18.75,4.3,6.2),(25.8,10.6,4.4),17); cam(s,x+'CAM_Bed2',(20.7,31.8,6.4),(26.6,25.6,3.9),18); cam(s,x+'CAM_Bath1',(7.75,20.5,6.3),(1.5,18.7,4.1),17); cam(s,x+'CAM_Bath2',(27.7,21.9,6.4),(25.3,17,4.1),16); cam(s,x+'CAM_Stair',(13.6,21.3,6.2),(14.7,9,7.2),20); cam(s,x+'CAM_Porch',(10.7,1.2,6),(4.6,14.5,4.6),19)
    cam(s,x+'CAM_Kitchen',(12.6,20.2,6.3),(16.8,27.6,4.2),18); cam(s,x+'CAM_Bed1',(11.0,23.6,6.4),(3.6,29.4,3.9),18); cam(s,x+'CAM_Right',(43,-27,5.6),(15.5,3.5,9.2),30); cam(s,x+'CAM_Front',(15,-52,6),(15,0,9.4),40); cam(s,x+'CAM_Left',(-11,-27,5.6),(15.2,3.5,9.2),29)
cam(plan3,'CAM_Top',(15,15.5,78),(15,17.9,0),62,False,(1500,1700))
bpy.context.window.scene=sc if bpy.context.window else sc
OUTB='../09_3D_Model/Modern_House_1080.blend'
bpy.data.orphans_purge(do_recursive=True) if False else None
import os; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUTB),compress=True)
print('objects',len(bpy.data.objects),'meshes',len(bpy.data.meshes),'MB',os.path.getsize(OUTB)/1e6)

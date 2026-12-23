# usage: python render.py SCENE CAMERA out.png [scale%] [samples] [threads]
import bpy,sys,os
s,c,o=sys.argv[1:4]; pc=int(sys.argv[4]) if len(sys.argv)>4 else 100; sm=int(sys.argv[5]) if len(sys.argv)>5 else 160; th=int(sys.argv[6]) if len(sys.argv)>6 else 0
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('../09_3D_Model/Modern_House_1080.blend')); S=bpy.data.scenes[s]; S.camera=bpy.data.objects[c]
S.render.resolution_x,S.render.resolution_y=S.camera['res']; S.render.resolution_percentage=pc; S.cycles.samples=sm; S.cycles.adaptive_threshold=.05; S.render.filepath=os.path.abspath(o)
if any(k in c for k in('Bed','Bath','Lounge','Drawing','Kitchen','Stair')): S.view_settings.exposure+=.45
if th: S.render.threads_mode='FIXED'; S.render.threads=th
bpy.ops.render.render(write_still=True,scene=s)

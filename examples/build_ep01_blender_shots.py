# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Sanad Cinema
"""The three Blender shots of THE PROPHETS Ep01 'Before the First Dawn' (no figures of any kind).

    blender -b --factory-startup -P examples/build_ep01_blender_shots.py -- --out E:/GICS_RENDERS/EP01/BLEND
    then render each .blend with rx570_fast_batch_render.py

SH_COSMOS    deep space: procedural star field + drifting golden dust, slow accelerating push-in (28 mm)
SH_GEOMETRY  golden eight-point star tessellation in dark emerald haze, push through three layers (50 mm)
SH_EMBERS    embers and dark smoke rising from the lower right of a black frame, tense push (85 mm)

Every object is plain mesh or curve data made here: no add-ons, no downloads, no Geometry Nodes.
"""
import argparse, math, os, random, sys
import bpy, bmesh
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import eevee_agx_cinema_rig as rig          # noqa: E402
import cosmos_camera_rigs as cams           # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser(prog='build_ep01_blender_shots')
ap.add_argument('--out', default=os.path.join(HERE, '..', 'renders', 'ep01'))
ap.add_argument('--frames', type=int, default=240)
ap.add_argument('--samples', type=int, default=24)
ap.add_argument('--only', default='')
A = ap.parse_args(argv)
os.makedirs(A.out, exist_ok=True)


def fresh_scene(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.name = name
    sc.frame_start, sc.frame_end = 1, A.frames
    rig.setup_render(sc, samples=A.samples, width=1920, height=1080, fps=24)
    rig.setup_agx(sc, look='Medium High Contrast')
    return sc


def sphere_cloud(name, n, bounds, rmin, rmax, seed, material, jitter_fn=None):
    """n tiny ico spheres joined in one mesh (cheap to draw, no instancing needed)."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    (x0, x1), (y0, y1), (z0, z1) = bounds
    for _ in range(n):
        p = Vector((rnd.uniform(x0, x1), rnd.uniform(y0, y1), rnd.uniform(z0, z1)))
        if jitter_fn:
            p = jitter_fn(p, rnd)
            if p is None:
                continue
        r = rnd.uniform(rmin, rmax)
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
        bmesh.ops.translate(bm, verts=ret['verts'], vec=p)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(material)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def star_world(sc, density=260.0, nebula=(0.16, 0.10, 0.28), nebula_strength=0.35):
    """Black sky with sharp procedural stars and a faint violet-teal nebula. No bright central body."""
    w = bpy.data.worlds.new('W_cosmos')
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    N = nt.nodes.new
    out = N('ShaderNodeOutputWorld')
    tc = N('ShaderNodeTexCoord')
    vor = N('ShaderNodeTexVoronoi')
    vor.inputs['Scale'].default_value = density
    mr = N('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = 0.0, 0.045
    mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = 1.0, 0.0
    pw = N('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 10.0
    sm = N('ShaderNodeMath'); sm.operation = 'MULTIPLY'; sm.inputs[1].default_value = 24.0
    em_s = N('ShaderNodeEmission')
    noise = N('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 1.6
    noise.inputs['Detail'].default_value = 8.0
    ramp = N('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.45, (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.85, (*nebula, 1)
    em_n = N('ShaderNodeEmission'); em_n.inputs['Strength'].default_value = nebula_strength
    add = N('ShaderNodeAddShader')
    L = nt.links.new
    L(tc.outputs['Generated'], vor.inputs['Vector'])
    L(vor.outputs['Distance'], mr.inputs['Value'])
    L(mr.outputs['Result'], pw.inputs[0])
    L(pw.outputs['Value'], sm.inputs[0])
    L(sm.outputs['Value'], em_s.inputs['Strength'])
    L(tc.outputs['Generated'], noise.inputs['Vector'])
    L(noise.outputs['Fac'], ramp.inputs['Fac'])
    L(ramp.outputs['Color'], em_n.inputs['Color'])
    L(em_s.outputs['Emission'], add.inputs[0])
    L(em_n.outputs['Emission'], add.inputs[1])
    L(add.outputs['Shader'], out.inputs['Surface'])
    return w


def build_cosmos():
    sc = fresh_scene('SH_COSMOS')
    star_world(sc)
    gold = rig.emission_material('M_dust_gold', color=(1.0, 0.72, 0.32), strength=6.0)
    sphere_cloud('DUST_near', 1400, ((-14, 14), (-10, 70), (-7, 7)), 0.006, 0.02, 11, gold)
    sphere_cloud('DUST_far', 2600, ((-60, 60), (70, 260), (-30, 30)), 0.03, 0.09, 12, gold)
    dust = [o for o in sc.objects if o.name.startswith('DUST')]
    for o in dust:                                    # very slow drift, opposite directions = parallax
        o.keyframe_insert('location', frame=1)
        o.location.x += 0.6 if o.name.endswith('near') else -1.5
        o.keyframe_insert('location', frame=A.frames)
    c = cams.make_camera('CAM_cosmos', lens=28, location=(0, -22, 0.6), target=(0, 200, 0))
    cams.push_in(c, 1, A.frames, distance=26.0, ease='EASE_IN')
    return sc


def eight_point_star(r_outer, r_inner):
    pts = []
    for k in range(16):
        r = r_outer if k % 2 == 0 else r_inner
        a = math.radians(22.5 * k)
        pts.append((r * math.cos(a), r * math.sin(a), 0.0))
    return pts


def build_geometry():
    sc = fresh_scene('SH_GEOMETRY')
    rig.world_haze(sc, density=0.035, color=(0.08, 0.32, 0.22), anisotropy=0.5, sky=(0.0, 0.012, 0.008))
    gold = rig.emission_material('M_geo_gold', color=(1.0, 0.68, 0.25), strength=1.6, metallic_base=(1.0, 0.72, 0.32))
    star = eight_point_star(1.0, 0.76)
    step = 2.3
    for layer, (y, cols, rows, depth) in enumerate(((0.0, 9, 5, 0.025), (9.0, 13, 7, 0.03), (20.0, 17, 9, 0.035))):
        cu = bpy.data.curves.new('GEO_L%d' % layer, 'CURVE')
        cu.dimensions = '3D'
        cu.bevel_depth, cu.bevel_resolution = depth, 2
        for i in range(cols):
            for j in range(rows):
                cx, cz = (i - (cols - 1) / 2) * step, (j - (rows - 1) / 2) * step
                sp = cu.splines.new('POLY')
                sp.points.add(len(star) - 1)
                for k, (x, z0, _) in enumerate(star):
                    sp.points[k].co = (cx + x, y, cz + z0, 1.0)
                sp.use_cyclic_u = True
        ob = bpy.data.objects.new('GEO_L%d' % layer, cu)
        ob.data.materials.append(gold)
        sc.collection.objects.link(ob)
        ob.rotation_euler = (0, math.radians(4 * (layer + 1)), 0)
        ob.keyframe_insert('rotation_euler', frame=1)
        ob.rotation_euler = (0, math.radians(4 * (layer + 1) + (8 if layer % 2 == 0 else -8)), 0)
        ob.keyframe_insert('rotation_euler', frame=A.frames)
    rig.motivated_key_rim(target=(0, 10, 0), key_az=-25, key_el=30, key_strength=2.5,
                          key_color=(1.0, 0.86, 0.66), rim_strength=900.0, rim_color=(0.5, 1.0, 0.8), rim_distance=16)
    c = cams.make_camera('CAM_geo', lens=50, location=(0.4, -14, 0.3), target=(0, 20, 0), fstop=2.8, focus_distance=14)
    cams.push_in(c, 1, A.frames, distance=19.0, ease='EASE_IN_OUT')
    return sc


def build_embers():
    sc = fresh_scene('SH_EMBERS')
    rig.world_haze(sc, density=0.0, sky=(0.0, 0.0, 0.0))
    hot = rig.emission_material('M_ember', color=(1.0, 0.32, 0.06), strength=14.0)
    H = 14.0

    def from_lower_right(p, rnd):                     # denser toward the lower right, thinning as it rises
        if rnd.random() > 0.35 + 0.65 * max(0.0, (p.x + 2) / 8):
            return None
        return p
    col = []
    for k in range(2):                                # two stacked copies loop seamlessly
        ob = sphere_cloud('EMBERS_%d' % k, 1800, ((-2, 6), (-2, 2), (0, H)), 0.008, 0.035, 21 + k, hot, from_lower_right)
        ob.location.z = -6.0 - k * H
        col.append(ob)
    for ob in col:
        z0 = ob.location.z
        ob.keyframe_insert('location', frame=1)
        ob.location.z = z0 + H
        ob.keyframe_insert('location', frame=A.frames)
        ad = ob.animation_data
        fcs = getattr(ad.action, 'fcurves', [])
        for fc in fcs:
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'
            fc.modifiers.new('CYCLES')
    # dark smoke: a volume box with animated noise density, lit from below by ember-coloured points
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(2.5, 0.0, 1.0))
    smoke = bpy.context.active_object
    smoke.name = 'SMOKE'
    smoke.scale = (9.0, 5.0, 9.0)
    m = bpy.data.materials.new('M_smoke')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    pv = nt.nodes.new('ShaderNodeVolumePrincipled')
    pv.inputs['Color'].default_value = (0.05, 0.045, 0.045, 1)
    tex = nt.nodes.new('ShaderNodeTexNoise')
    tex.noise_dimensions = '4D'
    tex.inputs['Scale'].default_value = 1.4
    tex.inputs['Detail'].default_value = 6.0
    tex.inputs['W'].default_value = 0.0
    tex.inputs['W'].keyframe_insert('default_value', frame=1)
    tex.inputs['W'].default_value = 2.5
    tex.inputs['W'].keyframe_insert('default_value', frame=A.frames)
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.48
    ramp.color_ramp.elements[1].position = 0.75
    mult = nt.nodes.new('ShaderNodeMath'); mult.operation = 'MULTIPLY'; mult.inputs[1].default_value = 3.0
    nt.links.new(tex.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], mult.inputs[0])
    nt.links.new(mult.outputs['Value'], pv.inputs['Density'])
    nt.links.new(pv.outputs['Volume'], out.inputs['Volume'])
    smoke.data.materials.append(m)
    for i, (x, z, e) in enumerate(((4.5, -3.5, 2500), (2.0, -2.5, 1500), (6.0, 0.5, 900))):
        L = bpy.data.lights.new('EMBER_glow_%d' % i, 'POINT')
        L.energy, L.color, L.shadow_soft_size = e, (1.0, 0.36, 0.08), 1.5
        o = bpy.data.objects.new(L.name, L)
        o.location = (x, -1.5, z)
        sc.collection.objects.link(o)
    if hasattr(sc.eevee, 'volumetric_end'):
        sc.eevee.volumetric_end = 80.0
    c = cams.make_camera('CAM_embers', lens=85, location=(1.2, -34, 1.0), target=(2.0, 0, 1.6), fstop=4.0, focus_distance=34)
    cams.push_in(c, 1, A.frames, distance=4.0, ease='EASE_IN')
    return sc


SHOTS = {'SH_COSMOS': build_cosmos, 'SH_GEOMETRY': build_geometry, 'SH_EMBERS': build_embers}
made = []
for name, fn in SHOTS.items():
    if A.only and name not in A.only.split(','):
        continue
    sc = fn()
    path = os.path.join(A.out, name + '.blend')
    bpy.ops.wm.save_as_mainfile(filepath=path)
    made.append(path)
    print('saved', path)
print('BUILT', len(made), 'shots')

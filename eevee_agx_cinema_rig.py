# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Sanad Cinema
"""EEVEE + AgX cinema rig for Blender 4.2 - 5.x, tuned for 8 GB AMD cards (RX 570 class).

Import from a Blender script (or run it once in Blender's Text Editor):

    import eevee_agx_cinema_rig as rig
    rig.setup_render(bpy.context.scene, samples=24, width=1920, height=1080, fps=24)
    rig.setup_agx(bpy.context.scene, look='Medium High Contrast', exposure=0.0)
    rig.world_haze(bpy.context.scene, density=0.004, color=(0.55, 0.62, 0.7))
    rig.motivated_key_rim(target=(0, 0, 0), key_az=-35, key_el=18, key_strength=4.0)

Every setting is applied with a guard: a property that does not exist in your Blender version is
skipped and listed in the returned report, instead of stopping the script.
"""
import math
import bpy
from mathutils import Vector

__all__ = ['setup_render', 'setup_agx', 'world_haze', 'motivated_key_rim', 'emission_material']


def _set(obj, attr, val, report):
    try:
        setattr(obj, attr, val)
        return True
    except Exception as e:  # property missing in this Blender version, or value not allowed
        report.append('%s.%s: %s' % (type(obj).__name__, attr, e))
        return False


def setup_render(scene, samples=24, width=1920, height=1080, fps=24, volumetric_samples=32,
                 volumetric_tile='8', raytracing=False, motion_blur=False, film_transparent=False):
    """EEVEE settings that stay fast on an 8 GB RX 570.

    samples: 16-32 is the useful range. EEVEE has no render denoiser; it converges by accumulating
    samples, so going below 16 shows noise in soft shadows and volumes.
    volumetric_tile '8' and 32 volume samples keep haze smooth at about a third of the cost of '4'/64.
    raytracing is off by default: on Polaris cards screen-space ray tracing is the most expensive switch.
    """
    report = []
    r = scene.render
    for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):  # 5.x name first, 4.2-4.x name second
        try:
            r.engine = eng
            break
        except Exception:
            continue
    report.append('engine=%s' % r.engine)
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, height, 100
    r.fps, r.fps_base = fps, 1.0
    _set(r, 'film_transparent', film_transparent, report)
    _set(r, 'use_motion_blur', motion_blur, report)
    ee = scene.eevee
    for attr, val in (('taa_render_samples', samples), ('use_raytracing', raytracing),
                      ('use_shadows', True), ('shadow_ray_count', 1), ('shadow_step_count', 6),
                      ('volumetric_tile_size', volumetric_tile), ('volumetric_samples', volumetric_samples),
                      ('volumetric_end', 300.0), ('use_volumetric_shadows', True),
                      ('volumetric_light_clamp', 0.0), ('use_gtao', True)):
        if hasattr(ee, attr):
            _set(ee, attr, val, report)
    r.image_settings.file_format = 'PNG'
    _set(r.image_settings, 'color_depth', '8', report)
    _set(r.image_settings, 'compression', 15, report)   # fast PNG writes; files are larger but frames finish sooner
    return report


def setup_agx(scene, look='Medium High Contrast', exposure=0.0, gamma=1.0):
    """AgX view transform with a look. Blender 4.x names looks 'AgX - <name>'; newer builds may use '<name>'."""
    report = []
    vs = scene.view_settings
    _set(scene.display_settings, 'display_device', 'sRGB', report)
    _set(vs, 'view_transform', 'AgX', report)
    for name in ('AgX - ' + look, look, 'None'):
        try:
            vs.look = name
            break
        except Exception:
            continue
    report.append('look=%s' % vs.look)
    vs.exposure, vs.gamma = exposure, gamma
    return report


def world_haze(scene, density=0.004, color=(0.55, 0.62, 0.7), anisotropy=0.35,
               sky=(0.0, 0.0, 0.0), sky_strength=1.0):
    """World colour plus a uniform volume scatter: the cheapest way to get depth and visible light shafts."""
    w = scene.world or bpy.data.worlds.new('World')
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Color'].default_value = (*sky, 1.0)
    bg.inputs['Strength'].default_value = sky_strength
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])
    if density > 0:
        vol = nt.nodes.new('ShaderNodeVolumeScatter')
        vol.inputs['Color'].default_value = (*color, 1.0)
        vol.inputs['Density'].default_value = density
        vol.inputs['Anisotropy'].default_value = anisotropy
        nt.links.new(vol.outputs['Volume'], out.inputs['Volume'])
    return w


def _aim(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def motivated_key_rim(target=(0.0, 0.0, 0.0), key_az=-35.0, key_el=18.0, key_strength=4.0,
                      key_color=(1.0, 0.82, 0.6), rim_strength=600.0, rim_color=(0.75, 0.85, 1.0),
                      rim_distance=12.0, fill=0.0, collection=None):
    """Sun key from a believable direction (low sun = long shapes), a large area rim behind the subject,
    optional weak fill. Angles in degrees: azimuth around Z from -Y, elevation above the horizon."""
    col = collection or bpy.context.scene.collection
    made = {}
    sun = bpy.data.lights.new('KEY_sun', 'SUN')
    sun.energy, sun.color = key_strength, key_color
    sun.angle = math.radians(1.5)
    o = bpy.data.objects.new('KEY_sun', sun)
    az, el = math.radians(key_az), math.radians(key_el)
    o.location = Vector(target) + Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * 30
    _aim(o, target)
    col.objects.link(o)
    made['key'] = o
    rim = bpy.data.lights.new('RIM_area', 'AREA')
    rim.energy, rim.color, rim.size = rim_strength, rim_color, 6.0
    o = bpy.data.objects.new('RIM_area', rim)
    o.location = Vector(target) + Vector((-math.sin(az), math.cos(az), 0.35)) * rim_distance
    _aim(o, target)
    col.objects.link(o)
    made['rim'] = o
    if fill > 0:
        f = bpy.data.lights.new('FILL_area', 'AREA')
        f.energy, f.size = fill, 10.0
        o = bpy.data.objects.new('FILL_area', f)
        o.location = Vector(target) + Vector((math.cos(az), math.sin(az), 0.5)) * rim_distance
        _aim(o, target)
        col.objects.link(o)
        made['fill'] = o
    return made


def emission_material(name, color=(1.0, 0.55, 0.15), strength=8.0, metallic_base=None):
    """Glowing material (embers, dust, geometry edges). With metallic_base=(r,g,b) the surface is
    polished metal that also glows a little: gold patterns read as metal, not as flat light."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    if metallic_base:
        bsdf.inputs['Base Color'].default_value = (*metallic_base, 1.0)
        bsdf.inputs['Metallic'].default_value = 1.0
        bsdf.inputs['Roughness'].default_value = 0.28
    else:
        bsdf.inputs['Base Color'].default_value = (0, 0, 0, 1)
    for key in ('Emission Color', 'Emission'):       # 4.0+ name first, 3.x name second
        if key in bsdf.inputs:
            bsdf.inputs[key].default_value = (*color, 1.0)
            break
    if 'Emission Strength' in bsdf.inputs:
        bsdf.inputs['Emission Strength'].default_value = strength
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return m

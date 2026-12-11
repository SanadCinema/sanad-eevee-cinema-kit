# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Sanad Cinema
"""Camera moves for slow, reverent documentary shots in Blender 4.2 - 5.x.

All moves key the camera (and an aim empty) with eased Bezier keys, so they play back the same in
the viewport and in a background render. Distances in metres, lens in millimetres, times in frames.

    import cosmos_camera_rigs as cam
    c = cam.make_camera('CAM_push', lens=28, location=(0, -30, 2), target=(0, 0, 2))
    cam.push_in(c, start=1, end=240, distance=8.0)            # slow accelerating push
    cam.orbital_sweep(c, center=(0, 0, 0), radius=20, height=6, deg_from=-20, deg_to=20, start=1, end=528)
    cam.dramatic_tilt(c, start=1, end=432, tilt_deg=25)
    cam.shadow_track(c, path_from=(-6, -4, 0.4), path_to=(2, -4, 0.4), start=1, end=552)
"""
import math
import bpy
from mathutils import Vector

__all__ = ['make_camera', 'push_in', 'orbital_sweep', 'dramatic_tilt', 'macro_push', 'shadow_track',
           'canyon_flythrough']


def _ease(obj, ease='EASE_IN_OUT'):
    ad = obj.animation_data
    if not ad or not ad.action:
        return
    fcurves = getattr(ad.action, 'fcurves', None)
    if fcurves is None:          # layered actions (5.x): walk the channelbags
        fcurves = []
        for layer in getattr(ad.action, 'layers', []):
            for strip in layer.strips:
                for cb in getattr(strip, 'channelbags', []):
                    fcurves.extend(cb.fcurves)
    for fc in fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
            kp.easing = ease if ease != 'LINEAR' else 'AUTO'
            if ease == 'LINEAR':
                kp.interpolation = 'LINEAR'


def make_camera(name, lens=35.0, location=(0, -10, 2), target=(0, 0, 0), sensor=36.0, fstop=None,
                focus_distance=None, clip_end=5000.0, collection=None, set_active=True):
    """Camera aimed at an empty (TRACK_TO), so moves stay framed on the subject.
    fstop enables depth of field (EEVEE renders it cheaply)."""
    col = collection or bpy.context.scene.collection
    cd = bpy.data.cameras.new(name)
    cd.lens, cd.sensor_width, cd.clip_end = lens, sensor, clip_end
    if fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
        cd.dof.focus_distance = focus_distance or (Vector(target) - Vector(location)).length
    cam = bpy.data.objects.new(name, cd)
    cam.location = location
    col.objects.link(cam)
    aim = bpy.data.objects.new(name + '_AIM', None)
    aim.empty_display_size = 0.5
    aim.location = target
    col.objects.link(aim)
    con = cam.constraints.new('TRACK_TO')
    con.target, con.track_axis, con.up_axis = aim, 'TRACK_NEGATIVE_Z', 'UP_Y'
    cam['aim'] = aim.name
    if set_active:
        bpy.context.scene.camera = cam
    return cam


def _aim_of(cam):
    return bpy.data.objects.get(cam.get('aim', ''))


def push_in(cam, start, end, distance, ease='EASE_IN'):
    """Move the camera `distance` metres toward its aim point. EASE_IN = accelerating push."""
    aim = _aim_of(cam)
    a = cam.location.copy()
    d = ((aim.location - a).normalized() if aim else Vector((0, 1, 0))) * distance
    cam.location = a
    cam.keyframe_insert('location', frame=start)
    cam.location = a + d
    cam.keyframe_insert('location', frame=end)
    _ease(cam, ease)


def macro_push(cam, start, end, distance=0.15, focus_follow=True):
    """Small push for macro shots (rain on clay): moves a few centimetres and keeps focus on the aim."""
    push_in(cam, start, end, distance, ease='EASE_IN_OUT')
    if focus_follow and cam.data.dof.use_dof:
        cam.data.dof.focus_object = _aim_of(cam)     # focus stays on the subject while the camera moves


def orbital_sweep(cam, center, radius, height, deg_from, deg_to, start, end, step=24):
    """Arc the camera around `center` at constant radius and height, keyed every `step` frames."""
    aim = _aim_of(cam)
    if aim:
        aim.location = center
    for f in range(start, end + 1, step):
        t = (f - start) / max(1, end - start)
        t = t * t * (3 - 2 * t)                      # smoothstep: eased start and end
        ang = math.radians(deg_from + (deg_to - deg_from) * t)
        cam.location = (center[0] + radius * math.sin(ang), center[1] - radius * math.cos(ang), center[2] + height)
        cam.keyframe_insert('location', frame=f)
    _ease(cam, 'LINEAR')


def dramatic_tilt(cam, start, end, tilt_deg=25.0, push=0.0):
    """Tilt up (positive) or down (negative) by raising/lowering the aim point, with an optional push."""
    aim = _aim_of(cam)
    if not aim:
        return
    dist = (aim.location - cam.location).length
    a = aim.location.copy()
    aim.keyframe_insert('location', frame=start)
    aim.location = a + Vector((0, 0, math.tan(math.radians(tilt_deg)) * dist))
    aim.keyframe_insert('location', frame=end)
    _ease(aim, 'EASE_IN_OUT')
    if push:
        push_in(cam, start, end, push, ease='EASE_IN_OUT')


def shadow_track(cam, path_from, path_to, start, end, look_ahead=3.0):
    """Low, slow lateral track (follows a creeping shadow line); the aim leads the camera by `look_ahead` m."""
    aim = _aim_of(cam)
    p0, p1 = Vector(path_from), Vector(path_to)
    dirv = (p1 - p0).normalized()
    cam.location = p0
    cam.keyframe_insert('location', frame=start)
    cam.location = p1
    cam.keyframe_insert('location', frame=end)
    if aim:
        aim.location = p0 + dirv * look_ahead + Vector((0, 4, -0.3))
        aim.keyframe_insert('location', frame=start)
        aim.location = p1 + dirv * look_ahead + Vector((0, 4, -0.3))
        aim.keyframe_insert('location', frame=end)
        _ease(aim, 'LINEAR')
    _ease(cam, 'LINEAR')


def canyon_flythrough(cam, points, start, end):
    """Fly through a list of (x, y, z) points; the aim always looks at the next point."""
    aim = _aim_of(cam)
    n = len(points)
    for i, p in enumerate(points):
        f = int(start + (end - start) * i / max(1, n - 1))
        cam.location = p
        cam.keyframe_insert('location', frame=f)
        if aim:
            nxt = points[min(i + 1, n - 1)]
            ahead = Vector(nxt) + (Vector(nxt) - Vector(p)) * 0.5
            aim.location = ahead
            aim.keyframe_insert('location', frame=f)
    _ease(cam, 'AUTO')
    if aim:
        _ease(aim, 'AUTO')

# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Sanad Cinema
"""Crash-safe, resumable PNG-sequence renderer for Blender (EEVEE), built for power cuts.

    blender -b shot.blend -P rx570_fast_batch_render.py -- --out E:/RENDERS/SHOT01 --state E:/RENDERS/STATE.json
    blender -b shot.blend -P rx570_fast_batch_render.py -- --out E:/RENDERS/SHOT01 --benchmark 10

What it guarantees
- Frames are rendered one at a time to <out>/frame_####.png. Never to a movie file.
- A frame that already exists and is larger than --min-kb (default 10 KB) is skipped, so after a crash
  or power cut you run the same command again and it continues at the first missing frame.
- Each frame is written to a temporary name and renamed when complete, so a cut mid-write never
  leaves a truncated PNG that would be mistaken for a finished frame.
- Progress (done/total, last frame, seconds per frame) goes to --state every --every frames
  (default 50) and at the end, written atomically (temp file + rename).
- --benchmark N renders N frames into <out>/_bench, prints seconds per frame and the time the whole
  shot would take, and exits without touching the real sequence.
"""
import argparse, json, os, sys, time
import bpy


def _args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    p = argparse.ArgumentParser(prog='rx570_fast_batch_render')
    p.add_argument('--out', required=True, help='folder for frame_####.png')
    p.add_argument('--state', default=None, help='STATE.json to update (optional)')
    p.add_argument('--shot', default=None, help='name used in STATE.json (default: .blend name)')
    p.add_argument('--start', type=int, default=None)
    p.add_argument('--end', type=int, default=None)
    p.add_argument('--min-kb', type=float, default=10.0)
    p.add_argument('--every', type=int, default=50)
    p.add_argument('--benchmark', type=int, default=0)
    return p.parse_args(argv)


def _atomic_json(path, data):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1)
    os.replace(tmp, path)


def _update_state(path, shot, info):
    if not path:
        return
    try:
        with open(path, encoding='utf-8') as f:
            st = json.load(f)
    except Exception:
        st = {}
    st.setdefault('renders', {})[shot] = info
    st['updated'] = time.strftime('%Y-%m-%d %H:%M:%S')
    _atomic_json(path, st)


def _render_frame(scene, frame, final_path):
    tmp = final_path[:-4] + '.part.png'
    scene.frame_set(frame)
    scene.render.filepath = tmp
    bpy.ops.render.render(write_still=True)
    os.replace(tmp, final_path)


def main():
    a = _args()
    sc = bpy.context.scene
    sc.render.use_overwrite = False
    sc.render.use_placeholder = False
    sc.render.image_settings.file_format = 'PNG'
    start = a.start if a.start is not None else sc.frame_start
    end = a.end if a.end is not None else sc.frame_end
    shot = a.shot or os.path.splitext(os.path.basename(bpy.data.filepath or 'untitled'))[0]

    if a.benchmark:
        bdir = os.path.join(a.out, '_bench')
        os.makedirs(bdir, exist_ok=True)
        times = []
        for f in range(start, min(end, start + a.benchmark - 1) + 1):
            t0 = time.time()
            _render_frame(sc, f, os.path.join(bdir, 'frame_%04d.png' % f))
            times.append(time.time() - t0)
        warm = times[1:] or times                    # the first frame includes shader compilation
        spf = sum(warm) / len(warm)
        total = end - start + 1
        print('BENCHMARK %s: first frame %.2fs, then %.2f s/frame -> %d frames ~ %.1f min'
              % (shot, times[0], spf, total, spf * total / 60))
        _update_state(a.state, shot + '_benchmark', {'sec_per_frame': round(spf, 3), 'first_frame_sec': round(times[0], 2),
                                                     'frames': total, 'estimate_min': round(spf * total / 60, 1)})
        return

    os.makedirs(a.out, exist_ok=True)
    total = end - start + 1
    done = rendered = 0
    t_all = time.time()
    spf = None
    last = None
    for f in range(start, end + 1):
        path = os.path.join(a.out, 'frame_%04d.png' % f)
        if os.path.exists(path) and os.path.getsize(path) > a.min_kb * 1024:
            done += 1
            continue
        t0 = time.time()
        _render_frame(sc, f, path)
        dt = time.time() - t0
        spf = dt if spf is None else spf * 0.9 + dt * 0.1
        rendered += 1
        done += 1
        last = f
        if rendered % a.every == 0:
            _update_state(a.state, shot, {'done': done, 'total': total, 'last_frame': last,
                                          'sec_per_frame': round(spf, 3), 'out': a.out, 'complete': False})
            print('%s: %d/%d frames (%.2f s/frame)' % (shot, done, total, spf))
    _update_state(a.state, shot, {'done': done, 'total': total, 'last_frame': last or end,
                                  'sec_per_frame': round(spf, 3) if spf else None, 'out': a.out,
                                  'complete': done == total, 'this_run_min': round((time.time() - t_all) / 60, 1)})
    print('%s: complete %d/%d, rendered %d this run' % (shot, done, total, rendered))


if __name__ == '__main__':
    main()

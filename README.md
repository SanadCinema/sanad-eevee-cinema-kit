# sanad-eevee-cinema-kit

**Three small Python modules for cinematic Blender EEVEE shots on a budget GPU, and a renderer that survives power cuts.** Written by Sanad Cinema for the web series *THE PROPHETS*, and tested on an 8 GB AMD Radeon RX 570 with Blender 5.3.1.

![The three example shots rendered by the kit: star field, eight-point star pattern in emerald haze, embers and smoke](docs/preview.jpg)

*The three example shots, frame 120 of 240, rendered on the RX 570 with this kit. No figures of any kind.*

[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
[![Blender 4.2–5.x](https://img.shields.io/badge/Blender-4.2%E2%80%935.x%20EEVEE-orange.svg)](https://www.blender.org)

## What is inside

| File | What it does |
|---|---|
| `eevee_agx_cinema_rig.py` | EEVEE render settings that stay fast on 8 GB AMD cards, AgX colour with a named look, world haze (volume scatter), a motivated sun key + area rim light, glowing and metal-glow materials. Every setting is version-guarded: a property your Blender lacks is skipped and reported, not fatal. |
| `cosmos_camera_rigs.py` | Camera + aim-empty rigs and eased moves: push-in, orbital sweep, dramatic tilt, macro push, shadow track, fly-through. |
| `rx570_fast_batch_render.py` | Renders a shot frame by frame to `frame_####.png`. Skips frames that already exist (> 10 KB), writes each frame to a temporary name first, logs progress to a `STATE.json`, and has a `--benchmark N` mode. After a crash or power cut, run the same command again. |
| `examples/build_ep01_blender_shots.py` | The three Episode 01 shots: star field with golden dust, golden eight-point star tessellation in emerald haze, embers and smoke. Plain mesh and curve data, no add-ons, no downloads. |
| `scrub_check.py` | Pre-publish scan for emails, local paths, keys and passwords. |

## Quick start

```bash
# 1. build the three shots (.blend files)
blender -b --factory-startup -P examples/build_ep01_blender_shots.py -- --out renders/ep01 --frames 240 --samples 24

# 2. benchmark 10 frames of one shot before committing to the whole sequence
blender -b renders/ep01/SH_COSMOS.blend -P rx570_fast_batch_render.py -- --out renders/ep01/SH_COSMOS --benchmark 10

# 3. render it (safe to stop and re-run at any time)
blender -b renders/ep01/SH_COSMOS.blend -P rx570_fast_batch_render.py -- --out renders/ep01/SH_COSMOS --state renders/STATE.json

# 4. frames to video
ffmpeg -framerate 24 -i renders/ep01/SH_COSMOS/frame_%04d.png -c:v libx264 -crf 18 -pix_fmt yuv420p SH_COSMOS.mp4
```

## Settings for an RX 570 (8 GB, Polaris)

- Cycles GPU rendering through HIP needs a Vega or newer AMD card, so on Polaris Cycles runs on the CPU only. EEVEE runs on the GPU and is the practical engine.
- Start at 24 samples. EEVEE has no render denoiser; it converges by accumulating samples, so below 16 soft shadows and volumes get noisy.
- Volumes are the expensive part. `setup_render()` uses tile size 8 and 32 volume samples; move to tile 4 / 64 samples only for hero stills.
- Screen-space ray tracing is off by default for speed.

## Benchmarks

Measured on 12 Dec 2026 with `rx570_fast_batch_render.py --benchmark 10`: AMD Radeon RX 570 8 GB, Windows, Blender 5.3.1 (Vulkan backend), 1920x1080, 24 EEVEE samples, shots built with `--frames 240 --samples 24`.

| Shot | First frame (includes shader compile) | Each frame after that | 240 frames, estimated |
|---|---|---|---|
| `SH_COSMOS` | 3.49 s | 0.71 s | about 2.9 min |
| `SH_GEOMETRY` | 3.91 s | 0.73 s | about 2.9 min |
| `SH_EMBERS` | 4.15 s | 0.78 s | about 3.1 min |

Full renders of all 240 frames, same machine, same night, with the plain render command (step 3 above):

| Shot | Per frame (moving average) | 240 frames, wall clock |
|---|---|---|
| `SH_COSMOS` | 0.73 s | 2.9 min |
| `SH_GEOMETRY` | 0.73 s | 3.2 min |
| `SH_EMBERS` | 0.83 s | 3.4 min |

Times include writing each PNG to disk. Your numbers will differ with driver, CPU and disk.

## Links

Sanad Cinema · YouTube [@SanadCinema](https://www.youtube.com/@SanadCinema) · Instagram [@sanadcinema](https://www.instagram.com/sanadcinema) · Facebook: Sanad Cinema · TikTok [@sanadcinema](https://www.tiktok.com/@sanadcinema)

## Support

If the kit saves you render time, you can support new episodes and more open tools through the channel. Issues and pull requests are welcome.

## License

Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

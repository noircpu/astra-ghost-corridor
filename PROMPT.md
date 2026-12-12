# Astra brief v3 (one shot): "The End of the Corridor" (10 s horror shot in Vork)

You are building one 10-second horror shot entirely in Vork 0.9.1 (`vork` on PATH; read `vork help` and every `vork help TOPIC` listed below before writing scene code). Work only inside this folder.

## 0. First-step verification (before authoring)
- Check `vork help cameras`, `vork help animation`, `vork help render`, `vork help profiles`, `vork help compositor`, `vork help fog`, `vork help cloth` and `vork help limits` to confirm:
  1. Native coordinate system (handedness and up-axis). Map the semantic axes used below — `W` (width: `-` left, `+` right), `H` (height: `0` floor, `+` up), `D` (depth: `0` camera start, `+` down corridor) — onto Vork's native axes.
  2. Frame indexing convention (0-based `0–239` vs 1-based `1–240`). The timing table below is **0-based (`0–239`)**; offset by `+1` if Vork is 1-based and note it in `notes/diagnostics.md`.
- Fix all random seeds (`seed = 1974` or deterministic offsets) across scatter, flicker, tremor, and procedural textures so preview stills match the final cloud GPU render 1:1.

## 1. Deliverable format & look-dev targets
- **Format**: 1920x1080, 24 fps, 240 frames (0–239), exactly 10.0 s. Silent (sound is added later).
- **Shot structure**: One continuous shot, zero editing cuts. Final blackout is achieved in-camera by Light 1 snapping to `0.0`.
- **Color & tone**: Cold blue-green 1970s clinical fluorescent (`linear RGB [0.76, 1.00, 0.91]`, ~5400K greenish bias). Tone mapper: AgX or Filmic (never raw linear clamp). Zero world/sky environment light (`env = [0, 0, 0]`).
- **Exposure readability (phone-safe dark)**: Expose dark without crushing mid-shadows to zero. Target lit corridor walls at `sRGB 28–55`, wet-floor specular highlights at `sRGB 130–200`, and lit-shot shadow valleys at `sRGB 6–14` (only true blackout beats drop to `sRGB 0–2`).
- **Film finish**: Subtle monochrome film grain (~2% amplitude) and gentle edge vignette (~15% corner falloff) in the final render profile if Vork supports post effects; omit or document if unavailable.
- **Sampling & stability**: Enable denoiser and indirect firefly clamping (`clamp ~ 4.0`). Shutter `180°` (`0.5` frame) for camera motion blur; **disable object motion blur on the ghost** (or verify stepped transforms produce zero blur) so position jumps never streak.

## 2. Camera
- **Position & aim**: Centered at `W = 0.0 m`, height `H = 1.52 m`, looking dead straight along `+D` (`pitch = 0°`, `yaw = 0°`, `roll = 0°`).
- **Lens**: **35 mm** full-frame equivalent (36 x 20.25 mm 16:9 sensor; ~54.4° horizontal / ~32.3° vertical FOV).
- **Motion**:
  - Frames `0–167`: Steady, slow dolly forward from `D = 0.00 m` to `D = 1.60 m` (ease-in over first 24 frames, linear mid-pull, ease-out into frame 167). Zero handheld shake.
  - Frames `168–211`: Dolly **stops completely** at `D = 1.60 m` (cameraman freezes). Add subtle organic handheld tremor on rotation only (`pitch/yaw/roll <= 0.25°` peak) using a seeded sum of 3 non-harmonic frequencies (`1.7 Hz + 4.3 Hz + 7.1 Hz` — never a single sine wave).
  - Frames `212–223`: Sharp damped recoil jolt on frame 212 (`+1.2°` pitch up, `-1.5°` roll, decaying exponentially over frames 212–223), camera position stays at `D = 1.60 m`.
- **Depth of field**:
  - Frames `0–151`: Aperture `f/4.0`, focus distance tracks the ghost's current `D` coordinate (stepped with her jumps).
  - Frames `152–211`: Aperture `f/4.0`, focus distance holds at `D = 7.0 m` (sharp empty mid-corridor).
  - Frames `212–223`: Aperture **`f/5.6`**, focus distance locked strictly to the ghost's **world-space eye coordinate (`D_eye`)** so the eye and bordering hair strands are tack-sharp (`~2.8 cm` DoF).
- `vork help cameras`, `vork help animation`.

## 3. The corridor (light-tight set)
- **Dimensions**: `2.4 m` wide (`W = -1.2` to `+1.2 m`), `2.8 m` high (`H = 0.0` to `+2.8 m`), spanning `D = -3.0 m` (solid sealed back wall behind camera) to `D = 22.0 m` (closed double doors at far end). All walls, floor, and ceiling must be light-tight with zero seams or gaps.
- **Far end (`D = 22.0 m`)**: Closed painted metal double doors with narrow vertical wired-glass vision panels backed by a sealed matte-black alcove (`albedo 0.01`, `roughness 1.0`, `2 m` deep) so the glass reads pitch black with faint reflections.
- **Floor**: `30 cm` grey-green linoleum tiles via procedural shader (grout grid + subtle per-tile tint variation + subtle crack normal lines). Damp/wet sheen modulated by procedural low-frequency noise (`roughness 0.08–0.22` in puddles, `0.45–0.60` in dry patches) concentrated along `D = 1.0–16.0 m` to catch long reflections of the overhead tubes and the ghost's silhouette.
- **Walls**: Lower half (`H = 0.0–1.25 m`) pale institutional green ceramic tile (procedural `15 cm` grid, subtle specular glaze, grimy base cove molding). Upper half (`H = 1.25–2.8 m`) faded off-white/greyish plaster with procedural peeling-paint wear (layered noise mixing matte plaster and semi-gloss paint roughness + subtle bump step — do not model individual paint flakes). Continuous wooden/metal handrail along both walls at `H = 0.90 m`.
- **Side doors**: 4 doors per side (`0.9 m` wide x `2.1 m` high, recessed frames) at `D = 3.2, 8.2, 13.2, 18.2 m`. Left doors ajar (`20–30°` inward) at `3.2 m` and `13.2 m`; right doors ajar at `8.2 m` and `18.2 m`; remaining doors closed. Every ajar door opens into a sealed `2 m`-deep matte-black alcove (`albedo 0.01`, `roughness 1.0`).
- **Props (procedural-friendly silhouettes only — no wheelchairs or upholstered gurneys)**:
  - Knocked-over stainless steel IV stand at `D = 10.4 m, W = -0.75 m` (left wall).
  - Overturned metal hospital utility cart / tray table at `D = 15.8 m, W = +0.70 m` (right wall).
  - `geo/scatter`: 25–40 bent/crumpled loose paper sheets + 3–4 fallen rectangular acoustic ceiling tiles along `D = 4.0–19.0 m`, keeping the center lane (`|W| < 0.35 m`) clear for clean floor reflections and ghost placement.
- **Ceiling lights**: **7 rectangular recessed fluorescent troffers** (`1.2 m` long along `D` x `0.30 m` wide, centered at `W = 0.0 m`, flush at `H = 2.75 m`) spaced every **`3.2 m`**:
  - `L1 = 1.0 m`, `L2 = 4.2 m`, `L3 = 7.4 m`, `L4 = 10.6 m`, `L5 = 13.8 m`, `L6 = 17.0 m`, `L7 = 20.2 m`.
  - **Crucial placement note**: `L1` at `D = 1.0 m` sits `0.60 m` behind the stalled camera (`D = 1.60 m`) and `0.92 m` **in front** of the ghost's close-up face (`D = 1.92 m`), ensuring harsh top-front illumination (`37°` angle) directly onto her eye on frame 212.
  - **Firefly hygiene**: Each fixture uses one rectangular area light (`1.15 x 0.25 m`, pointing `-H`) paired with a visible emissive tube/diffuser mesh whose shadow-casting and indirect diffuse contribution are disabled (camera + glossy reflections only) so the tube neither blocks the area light nor double-samples noise.
- **Ground mist (analytic fog only — do NOT use `sim/smoke`)**: Low volumetric height fog (`H = 0.0–0.22 m` fading smoothly to `0` by `H = 0.35 m`), low density so floor reflections stay crisp, modulated by slow 3D procedural noise drifting toward `-D` at `0.15 m/s` (`single-scattering` / `0–1` volume bounces for CPU speed). Drop any requirement for fog parting around feet.
- `vork help geo`, `vork help geo/scatter`, `vork help materials`, `vork help lights`, `vork help fog`.

## 4. The ghost
- **Two-rig strategy (required for procedural fidelity and physics stability)**:
  1. **Full-body corridor rig (frames `0–151`)**: `1.65 m` tall, very thin woman, bare soiled feet **flat on the floor** (`H = 0.0 m`, no floating), arms hanging straight down at her sides, head bowed `~18°` until frame 124 (then snapped level/up looking straight down `-D`). Long damp dirty-white cotton nightgown reaching ankles; dense straight black hair curtain hanging past the chest, completely hiding the face.
  2. **Hero close-up head/hair rig (frames `212–223`)**: Activated only for the final scare (`full-body rig` hidden or seamlessly replaced at `D_eye = 1.92 m`, `H_eye = 1.52 m`, `W = 0.0 m`). Dense, matted, slightly wet black hair strands/ribbons completely filling the `32.9 x 18.5 cm` frame edge-to-edge, **deterministically parted** to form a narrow asymmetric vertical slit (`~4 cm` wide, centered near `W = +0.03 m, H = 1.52 m`) exposing a deeply shadowed pale orbital socket and **one wide, unblinking eye** (`~2.8 cm` wide): smooth high-gloss wet cornea (`IOR 1.38`, `roughness 0.02`, clearcoat `1.0`) catching one sharp rectangular specular reflection of `L1`, large dark dilated pupil, desaturated pale grey-blue iris ring, damp pale-grey sclera with subtle reddish-brown tint only in the shadowed inner corner (no drawn procedural vein lines).
- **Materials (strictly physical — NO glow, NO translucency)**:
  - **100% opaque, zero emission, casts normal shadows.**
  - Nightgown: dull grey-white cotton (`albedo ~ 0.42–0.50`, `roughness 0.80`), darkened damp grime gradient on the bottom `30 cm` (`albedo ~ 0.12`, `roughness 0.35`).
  - Skin: cold desaturated corpse-grey (`albedo ~ 0.35–0.40`, `roughness 0.45–0.55`, subtle clammy specular).
  - Hair: very dark charcoal-black (`albedo ~ 0.02`, anisotropic or `roughness 0.25–0.35` so light catches wet individual edges).
- **Cloth & hair motion (teleport-safe)**:
  - Never run a live world-space cloth/hair simulation across teleport keyframes (world-space jumps will explode the solver).
  - Compute slow draught sway (`0.25–0.4 Hz`, small `2–4 cm` hem/strand amplitude) either via a local-space cloth sim cached at origin (`vork help cloth`) or deterministic height-weighted procedural vertex displacement, then parent the rig to stepped world-space `(W, D)` keyframes.

## 5. Timing (0-based frames at 24 fps, 240 frames total)
- **Steady hum flicker**: Active lights carry seeded subtle noise (`±2%` brightness per frame; `±5%` on `L1` during frames `168–197`).
- **Standard 6-frame light sputter curve** (multiplier applied to fixture intensity starting at `f_start`): `[0.20, 0.85, 0.10, 0.55, 0.00, 0.00]`, then permanently `0.00`. The fixture hits `0.00` on `f_start + 4`; the ghost's stepped transform snaps on that exact `f_start + 4` frame (always landing `1.4–1.6 m` behind the next active light, inside the dark zone).

| Time | Frames | Lighting State | Ghost State (`W`, `D`) |
| --- | --- | --- | --- |
| 0.00–1.50 s | 0–35 | `L1–L7` all ON (`1.0x`, ±2% hum). | Full-body rig at `W = -0.35 m, D = 21.0 m` (partially tucked left near far doors, head bowed). |
| 1.50–1.75 s | 36–41 | `L7 (20.2 m)` sputters (`36–39`), hits `0.0` on **frame 40**. | Snaps on **frame 40** to `W = -0.20 m, D = 18.6 m` (inside `L7` dark edge behind `L6`). |
| 2.42–2.67 s | 58–63 | `L6 (17.0 m)` sputters (`58–61`), hits `0.0` on **frame 62**. | Snaps on **frame 62** to `W = +0.15 m, D = 15.2 m` (inside `L6` dark edge behind `L5`). |
| 3.21–3.46 s | 77–82 | `L5 (13.8 m)` sputters (`77–80`), hits `0.0` on **frame 81**. | Snaps on **frame 81** to `W = 0.00 m, D = 12.0 m` (dead-center, dark edge behind `L4`). |
| 3.83–4.08 s | 92–97 | `L4 (10.6 m)` sputters (`92–95`), hits `0.0` on **frame 96**. | Snaps on **frame 96** to `W = 0.00 m, D = 8.8 m` (behind `L3`, long shadow stretching forward). |
| 4.42–4.67 s | 106–111 | `L3 (7.4 m)` sputters (`106–109`), hits `0.0` on **frame 110**. | Snaps on **frame 110** to `W = 0.00 m, D = 5.6 m` (behind `L2`, silhouette + wet reflection clear). |
| 5.00–5.25 s | 120–125 | `L2 (4.2 m)` sputters (`120–123`), hits `0.0` on **frame 124**. | Snaps on **frame 124** to `W = 0.00 m, D = 3.8 m` (dim edge of `L1` spill; **head snaps UP** facing camera). |
| 5.25–6.29 s | 126–151 | Only `L1 (1.0 m)` ON (`1.0x`). Dread hold. | Frozen at `W = 0.00 m, D = 3.8 m` (only hair/hem gently swaying), casting a long faint shadow behind her. |
| 6.33–6.96 s | 152–167 | `L1` snaps hard OFF (`0.0`). Pitch black (`16` frames). | Full-body rig hidden on frame 152. Camera finishes dolly at `D = 1.60 m`. |
| 7.00–8.21 s | 168–197 | `L1` snaps hard ON (`1.0x`, ±5% hum). **Pattern break.** | **CORRIDOR COMPLETELY EMPTY** (`30` frames = `1.25 s`). Camera frozen at `D = 1.60 m` with subtle panic tremor. |
| 8.25–8.79 s | 198–211 | `L1` snaps hard OFF (`0.0`). Pitch black (`14` frames). | Hero close-up rig staged at `D_eye = 1.92 m, H_eye = 1.52 m` (`0.32 m` from lens). |
| 8.83–9.29 s | 212–223 | `L1` slams ON at **`1.6x` intensity** (`+0.7` stop surge, ±4% buzz). | **THE SCARE (`12` frames = `0.50 s`)**: Hero rig fills frame; eye locked into lens with sharp `L1` catchlight. Over frames `212–223`, head surges `0.05 m` closer (`D_eye = 1.92 -> 1.87 m`) and tilts `5°`; camera recoils in rotation. |
| 9.33–9.96 s | 224–239 | `L1` snaps hard OFF (`0.0`). Pure black (`16` frames). | Scene remains dark (`RGB 0,0,0`) to end of shot. |

## 6. Delivery order, profiles, and self-checks (one shot: no director review in between)
The director will NOT review intermediate stills. You own the result. Work autonomously to the end.
1. **Separate render profiles** in `scene/`: `preview` (960x540, fast, used by you on CPU) and `final` (1920x1080, production samples + denoiser + grain/vignette, 240 frames 0-239, written straight to one MP4 using Vork's own MP4/sequence output, `vork help parallel-mp4`, `vork help outputs`).
2. **Self-check loop**: render the 5 diagnostic stills at 960x540 into `keyframes/` (frames 12, 100, 136, 180, 214). Open and look at each PNG yourself, and log quantitative diagnostics to `notes/diagnostics.md` (luminance percentiles, % black, % clipped, projected bounding boxes of ghost and eye, cloth displacement across 95->96->97). Fix whatever fails this brief and re-render. Up to 4 rounds. Judge like a horror director: is she readable on a phone, is the corridor scary, is the eye clearly visible and frightening at 214, does anything look like a toy primitive.
3. **Motion sanity**: render a 240-frame 320x180 low-sample proxy MP4 to `notes/proxy.mp4` and check the timing table is right (light deaths, ghost jumps, empty beat, scare, black ending). Fix and repeat if wrong.
4. **Do NOT render the final 1080p 240 frames yourself**: your sandbox has no GPU. Instead write the exact one-line command that renders the final MP4 to `out/ghost-corridor_v1.mp4` into `notes/render_command.txt`, runnable from this folder with `vork` on PATH, no edits needed.
5. Final report: what you built, how each self-check came out, workarounds, remaining risks.

## 7. Rules & degradation priority
- Directory layout: scene generation & diagnostic scripts in `src/`, Vork scene/config files in `scene/`, stills in `keyframes/`, reports & cloud render command in `notes/`.
- No network, no paid services, no installs, no downloaded assets.
- CPU-only sandbox: keep preview renders small. If you use the Vork Python SDK, run it with `uv run --no-project --with numpy --with https://github.com/voyager-so/vork/releases/download/v0.9.1/vork-0.9.1-py3-none-any.whl python ...` (already cached; no network) and call the `vork` already on PATH; writing JSON directly is also fine.
- **Never silently drop a feature.** If a Vork capability is missing or broken, log it in `notes/diagnostics.md` and preserve priorities in strict order:
  1. Lighting timing, front-lit climax eye, and phone-screen exposure readability
  2. Wet-floor reflections and analytic low ground mist
  3. Subtle local-space cloth/hair sway
  4. Secondary props and film-grain/vignette post pass

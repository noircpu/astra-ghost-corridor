# The End of the Corridor

A 10-second horror shot built entirely from code by Astra 6.3, rendered with [Vork](https://github.com/voyager-so/vork) inside [Voyager](https://voyager.so).

No video generation model. No reference images. No downloaded assets. Astra was given the written brief in [PROMPT.md](PROMPT.md) and built the whole scene by itself: the corridor, the lights, the fog, the ghost and the timing of every frame.

![Contact sheet](media/contact-sheet.png)

![The eye, frame 214](media/eye-frame214.png)

Silent render: [media/ghost-corridor_silent.mp4](media/ghost-corridor_silent.mp4)

## Numbers

| | |
| --- | --- |
| Scene build by Astra 6.3 | 16.5 minutes, 127K tokens, 829 lines of code |
| Output | 1920x1080, 24 fps, 240 frames, 10 s |
| Render | Path traced, 128 samples per pixel, 6 bounces, denoised |
| Hardware | 4 cloud GPUs (RTX PRO 6000) in parallel, about 12 minutes |
| Per frame | About 10 seconds per frame per GPU |

## Render it yourself

1. Install Vork 0.9.1 (see the [Vork releases](https://github.com/voyager-so/vork/releases/tag/v0.9.1)) and run `vork setup` once.
2. From this folder:

```sh
vork render scene/corridor.json --profile scene/final.json --set resolution=1920x1080 --set denoise=true --frame-start 0 --frame-end 239 --no-audio --out out/ghost-corridor.mp4
```

A quick low-resolution pass:

```sh
vork render scene/corridor.json --profile scene/preview.json --set resolution=960x540 --out out/preview.mp4
```

Vork needs a ray-tracing GPU (Apple Silicon or a recent NVIDIA card). The full render is heavy; split the frame range across machines with `--frame-start` / `--frame-end` and join the pieces.

## What's here

- `scene/` the Vork scene: `corridor.json` (the shot), `shapes.bin` (geometry), three custom materials (`*.slang`), render profiles `final.json` and `preview.json`, and `study.json` (a copy used by the check scripts).
- `src/` the scripts Astra wrote: `build.py` generates the scene; the rest are its own checks and preview tools.
- `PROMPT.md` the brief Astra worked from.
- `media/` a silent render, the scare frame and a contact sheet.

The released film's soundtrack is not included.

## License

Code in `src/` is MIT (see [LICENSE](LICENSE)). The scene, prompt and media are CC BY 4.0 (see [LICENSE-CC-BY-4.0.md](LICENSE-CC-BY-4.0.md)).

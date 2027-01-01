---
name: cafe-code-video
description: Create and revise code-driven videos (MP4) with Canvas, SVG, HTML/CSS, Three.js, Remotion, Manim, or p5.js — deterministic frame(t) capture, sound, visual review, and MP4 verification. Use for rendered explainers, procedural animations, motion graphics, promos, and music-synchronized films. Not for general web apps, scroll-driven HTML stories, or AI footage models.
---
# SN Code Video

> **速览（Quick Reference）**
> - **输入**：视频主题/分镜文案、时长与配乐规格（无需外部素材也可纯代码绘制）
> - **输出**：确定性渲染的 MP4 视频、逐帧截图与视觉验收记录
> - **不适用**：普通网站开发、滚动驱动 HTML 叙事（用 cafe-motion-html）、视频大模型直接生成片段
> - **模型 API 依赖**：不调用 Cafe API（本地 Canvas/Playwright/FFmpeg 渲染与编码）


A code video is a program `frame(t) → image`, sampled at `t = i / fps` and encoded. Almost every failure in this kind of work is one of four things: the film is never finished, the picture depends on wall-clock time, nobody looked at the frames, or the file does not match the brief. This skill prevents those four.

## Setup and paths

Use a separate project folder for the video source, `SPEC.md`, build files, and outputs. Resolve `SKILL_DIR` to the absolute directory containing this `SKILL.md`, whether installed in the agent's skills directory or used from this repository. Run project commands from the video project folder; invoke bundled scripts through `"$SKILL_DIR/scripts/..."` so they do not depend on the current working directory. Set `SKILL_DIR` again in each shell session if needed.

Environment gotchas (Windows):
- `python` and `python3` are both **command names for Python 3** — the language version is rarely the issue. On Windows `python3` is often a Microsoft Store stub that exists on `PATH`, exits 0 and prints nothing, so `command -v python3` succeeds while the gate silently emits nothing useful. The bundled `.sh` gates probe each candidate for real output (`python3` then `python`) and accept `PYTHON=...` as an override; never decide from `command -v` or from an exit code alone. When writing your own scripts, call the interpreter that has PIL/numpy by full path.
- The bundled `.sh` gates need a POSIX shell. On Windows run them under Git Bash (`& "C:\Program Files\Git\bin\bash.exe" -c '...'`); `sh` is not a PowerShell command, and `bash` on the PATH may be the WSL launcher, which cannot see Windows paths. `scripts/win_gate.ps1` wraps this for you and runs check_video + audio_check + sync_check in one call.
- Installing Playwright's Chromium from default CDN can hang on unreachable `cdn.playwright.dev`: set `PLAYWRIGHT_DOWNLOAD_HOST=https://cdn.npmmirror.com/binaries/playwright` and retry (`npx playwright install chromium`).
- `capture.mjs` resolves `playwright` via `createRequire(project_dir/package.json)` — install `playwright` in the project folder or a parent folder's `package.json` (e.g. a shared `D:/AI/video-tasks/package.json` works for all project subfolders).
- ffmpeg does **not** create directories for image2 outputs: `-vf ... build/strip/%02d.jpg` fails with "Could not open file" when `build/strip` does not exist. Create it first.
- `-v error` silences the `loudnorm`/`ebur128` output you are trying to read. Measure with `-v info` (or no `-v` flag) and filter the log afterwards; with `-v error` the JSON is simply absent and the measurement looks empty.
- **Startup check in one command (~0.3 s):** run `python "$SKILL_DIR/scripts/env_check.py"` once before building (add `--need browser,tts,music,whisper,node-canvas` for the stack you picked, `--project <video project>` to resolve its `node_modules`). It checks modules with `find_spec` (no real import), binaries by PATH + known Windows paths, and node packages/Chromium on the filesystem. Do **not** probe by running `pip install -r requirements.txt`, `npx playwright --version`, `npm ls -g` (~7.5 s), `fc-list`, or `import scipy/librosa/edge_tts` (1–3 s each) at startup; install only what the chosen renderer/audio workflow actually needs, when it needs it. `env_check.py` is the single source of truth for what is installed — don't re-probe mid-run. In particular `scripts/synth.py` is **numpy-only** (no `soundfile`): `requirements.txt` extras (`soundfile`, `librosa`, `faster-whisper`) are per-workflow optional, so `python -c "import soundfile"` failing with exit 1 is not an error and needs no follow-up.

Requirements: Node.js 18+ for browser capture, Python 3, FFmpeg/ffprobe with libx264 and AAC, and fonts covering the requested language. Install Playwright (with Chromium) or Puppeteer in the **video project**; the capture helper resolves its packages there first. Python audio dependencies are listed in `requirements.txt`; edge-tts needs network access, and faster-whisper needs downloaded model weights for transcription checks. Install only the tools required by the chosen renderer and audio workflow. Setup and invocation examples live in the upstream source repository (`docs/cafe-code-video.md` English guide and its Chinese counterpart); these repository guides are not bundled and are not required when the skill folder is installed on its own.

Deliver the playable MP4, source code and reproduction commands, `SPEC.md`, `VERIFY.md`, and a contact sheet. Audio stems and timing data belong in the project when sound is used.

## 0. Read the craft guides you need

Reference paths are relative to this skill folder; output and input paths in commands are relative to the video project. Besides this file it holds craft guides in `references/` and helper scripts in `scripts/` (audio packages in `requirements.txt`). Read every guide that matches the request before writing `SPEC.md`; most videos need two or three.

| Guide | Read when the request has… |
|---|---|
| [`references/explainer-diagrams.md`](references/explainer-diagrams.md) | anything to teach or explain: math, science, history, processes, data |
| [`references/stylized-looks.md`](references/stylized-looks.md) | a named style, medium or artist (ink wash, pixel art, cut paper, vaporwave, watercolour, …) |
| [`references/simulations-and-generative.md`](references/simulations-and-generative.md) | particles, flocks, cellular automata, physics, fields, shaders, generative patterns |
| [`references/character-and-creature-motion.md`](references/character-and-creature-motion.md) | people, animals or creatures that move or act |
| [`references/threejs-scenes-and-cameras.md`](references/threejs-scenes-and-cameras.md) | a 3D scene, product or camera move |
| [`references/motion-graphics-and-promos.md`](references/motion-graphics-and-promos.md) | kinetic type, UI, logos, product or brand promos |
| [`references/sound-design-and-narration.md`](references/sound-design-and-narration.md) | any audio: narration, music, effects, ambience |
| [`references/music-and-beat-sync.md`](references/music-and-beat-sync.md) | music-led films, beat-cut picture, supplied tracks or lyrics |

A request that names a style always needs [`references/stylized-looks.md`](references/stylized-looks.md), and a film with any audio always needs [`references/sound-design-and-narration.md`](references/sound-design-and-narration.md).

## 1. Finish the film

- The deliverable is a playable video that meets the brief. Code, stills, a plan or a preview are intermediate results. Keep working until the final file exists and has passed section 6.
- Decide composition, palette, easing and implementation details yourself and note the choices in `SPEC.md`. Ask the user only about the few open choices that would change the whole film (for example language, aspect ratio, length, or whether there is a voice), and only when you can ask; otherwise choose a sensible default and say which.
- Budget the time. Get a rough full-length render early (even ugly), then improve it. A finished, slightly plain film beats an unfinished ambitious one.
- Timebox sub-problems. If one problem (recalling an exact pattern or constant, tuning one effect, chasing one bug) has taken about 30 minutes without visible progress, change approach: simplify the effect, derive the value from its definition, use the reference data in the craft guides, or fall back to a design that does not need it. Do not spend hours reconstructing data from memory.

## 2. Turn the brief into a spec

Before writing code, write `SPEC.md` in the project folder:

- **Format:** width × height, fps, duration (target and allowed range), frame count = round(duration × fps), loop or not, and audio: required, forbidden, or left open. When it is open, decide from the brief whether sound would serve the film (section 10). Write the sound requirements (type, voice language, fixed lines, sync points) into the spec too.
- **Exact copy:** every on-screen string the brief fixes, verbatim, in order. Nothing else may claim facts, prices or specifications.
- **Facts and numbers:** every value the picture must show or obey (dates, physical constants, data values, counts). Note the source the brief gives.
- **Assets:** each supplied file and how it must be used (unaltered logo, screenshot fidelity, photo kept photographic).
- **Must-haves:** one line per requirement in the brief ("camera orbits counterclockwise ~90°", "dominoes never interpenetrate"). Each line becomes a check in section 6. Add machine-checkable layout lines derived from your own geometry (e.g. "formula right edge 1470 < N counter left edge 1552", "waveform right end ≤ 1838 px", "no captions drawn in [42.2, 46]") and check them with `text_audit.mjs` (section 5).

Choose the stack for the content, not out of habit:

| Content | Good default |
|---|---|
| 2D diagrams, math, particles, pixel art, painterly textures | Canvas 2D (browser or `@napi-rs/canvas` in Node) |

**Narration-driven timelines: measure the voice BEFORE locking DUR.** If lines have narration (not just music), run `tts.py` on `lines.json` first, then run `scripts/narration_windows.py` (section 10) to compute speech spans, subtitle windows and required duration. Subtitles that fade in/out over 0.26 s need their fade-out START ≥ 0.3 s before the next beat; give every line `characters / 4.5 + 1.5` s of window. Write these windows into `SPEC.md` and reference the SAME constants in both the page and the `build_audio.py` script. Changing DUR after a full render wastes the entire render (measured: TTS line of 7.09 s vs a 6.0 s caption slot forced 44 s → 46 s and a full re-render).
| Crisp vector shapes, UI, kinetic type, logos | SVG / HTML+CSS driven by a paused timeline, or Remotion |
| LaTeX-heavy math | Manim (or KaTeX/MathJax rendered to SVG) |
| 3D scenes, products, cameras | Three.js (see [`references/threejs-scenes-and-cameras.md`](references/threejs-scenes-and-cameras.md)) |
| Shaders, aurora, fields, post effects | WebGL / GLSL fragment shaders |

## 3. Time is the only input

- Expose one entry point that draws the exact state at time `t`, for example `window.seek = async (t) => {...}` plus `window.READY = true` once fonts and images are loaded. Frame `i` is rendered at `t = i / fps`.
- The same `t` must always give the same image, in any order, in a fresh page. Forbidden: `Date.now()`, `performance.now()`, `requestAnimationFrame` loops that advance state, CSS transitions/animations left running, a playing GSAP timeline, unseeded `Math.random()`, state carried over from the previous frame.
- GSAP: build a `paused: true` timeline and call `tl.seek(t)`. CSS animations: set `animation-play-state: paused` and a negative `animation-delay`, or compute styles from `t` yourself. Remotion: derive everything from `useCurrentFrame()`.
- Randomness: seed once, then keep values. A tiny seeded generator is enough:

```js
function mulberry32(a){return function(){a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
```

- Simulations (physics, flocks, cellular automata, crowds) are computed once with a fixed time step and seed, stored, and sampled by `t` (interpolate between stored steps). Never integrate inside the render call.
- Easing: write it as functions of `t` (`smoothstep`, cubic in/out, closed-form damped springs). A value that changes target several times is a sum of eased segments, still a pure function of `t`.

## 4. Capture and encode

- **Browser pages:** `scripts/capture.mjs` serves the project folder, opens the page in headless Chromium (Playwright or Puppeteer, resolved from the project's `node_modules` first), calls `seek(t)` for each frame and pipes screenshots into ffmpeg:
  `node "$SKILL_DIR/scripts/capture.mjs" <project_dir> --page index.html --fps 30 --dur 12 --size 1920x1080 --out out/video.mp4`
  Test it on 2–3 frames (`--frames 3`) before anything else. If Chromium cannot start (for example missing system libraries) and you cannot fix that quickly, switch early to a path that needs no browser: Canvas 2D in Node with `@napi-rs/canvas`, or Manim. Do not spend your time fighting the browser.
  - **Speed:** on Windows/Playwright a 1080p PNG screenshot costs ~630 ms/frame while JPEG costs ~50 ms — profile once (`--frames 24`), and if PNG is the bottleneck use `--jpeg` (q95; output is still yuv420p/tv). Use `--workers N` to render with N browser pages in parallel (frames go to a temp dir, then one encode pass; `--keep-frames` keeps them). Combine: `--jpeg --workers 6` turned a 9.7 min render into 3.2 min at 1080p.
  - **Fix one scene only:** re-render just that span (`--start S --frames N`) with identical encode settings, then losslessly concat segments: `ffmpeg -f concat -safe 0 -i list.txt -c copy out.mp4`. Never re-render the whole film for a one-line change.
  - Keep per-frame page work cheap: cache gradients/sprites offscreen (build once, `drawImage` per frame), prefer layered strokes over `shadowBlur` on long paths, avoid full-screen `createRadialGradient` fills per frame (they cost seconds per frame in software rendering).
  - **Draft-first review (no render needed):** the page IS the video. Ship a tiny preview player with the page (play button + scrubber bound to `window.seek`), gated so it never appears during capture (`if (!navigator.webdriver)` or `?noplayer`). The human scrubs the draft in a browser while the agent reviews in parallel; encode MP4 only after both sign off. The agent's fastest review channels, in order: (1) **data-layer asserts** via `page.evaluate` (read scene state, `measureText` boxes, on-canvas bounds — ~5 ms each, no pixels); (2) **cropped region grabs** (draw a sub-rect to a small offscreen canvas + `toDataURL` — a few ms); (3) full frames via CDP JPEG screenshot (~50 ms; PNG is ~630 ms, avoid for review). Full-frame `canvas.toDataURL` is NOT faster than CDP JPEG (~155 ms — in-page encode + base64 transfer); pixel checks stay for final acceptance only. A ready-made data-layer check: `node "$SKILL_DIR/scripts/text_audit.mjs" . --times <list>` (hooks `fillText` and measures text with `measureText`, so it works even on pages drawn only with Canvas 2D — see §5 for flags).
- **Node canvas:** draw each frame with `@napi-rs/canvas` and write raw RGBA to ffmpeg's stdin (`-f rawvideo -pix_fmt rgba -s WxH -r FPS -i -`).
- **Remotion / Manim:** use their own renderers, then re-encode if the codec or pixel format differs from the spec.
- Encode for compatibility: `-c:v libx264 -pix_fmt yuv420p -crf 18 -preset medium -movflags +faststart`. A film without sound has no audio stream (`-an`), not a silent track. Sound is muxed in a separate step (section 10). Width and height must be even.
- Headless WebGL may fall back to software rendering, which is slow. Measure the time per frame on a short range first and plan the full render from it. Render previews at half resolution if needed, but the final at full size.
- Keep each render in a new versioned path; never overwrite the last good film until the new one passes its checks.
- **Frame budget:** before building the whole film, time one full-resolution frame of the busiest moment. Aim for roughly ≤ 300 ms/frame (a 100 s film at 30 fps is then 15 min per full render) so that several review passes fit. If a hand-written NumPy/PIL compositor is far slower, do not optimize it for hours: move the drawing to Canvas 2D or WebGL, which composite layers natively. In NumPy, avoid per-frame work on whole huge textures (boolean-mask assignment into multi-thousand-pixel float arrays, full-frame `np.roll`); crop to the visible window and precompute static layers once.
- **Long renders:** a 2-minute film at 30 fps is 3,600 frames. Measure ms/frame early and multiply. Render independent chunks in parallel with `--start` and `--frames` (each chunk to its own file, all from the same `seek(t)` code), then join them losslessly: list the chunks in `chunks.txt` (`file 'part_000.mp4'` …) and run `ffmpeg -f concat -safe 0 -i chunks.txt -c copy video.mp4`. Check the joined frame count.

### Long jobs and background processes

- **Smoke-test before a long run.** Run any bake, simulation or render on a tiny case first and assert that it does something: state changes after N steps, the output file grows, an invariant holds. A stepping function whose result is never assigned bakes nothing for half an hour.
- Write each run to a new file name and print progress with `flush=True` to a log. Before you inspect a result, confirm it came from the run you just started (timestamp, a config line in the log), not from an older file.
- Record the PID of a background job (`echo $! > build/sim.pid`) and stop it with `kill $(cat build/sim.pid)`. `pkill -f <pattern>` can match your own shell command and kill it.
- The machine may be shared with other jobs. Measure throughput on the real run and re-plan from that; do not assume an earlier measurement still holds.

## 5. Look at the frames

Layout and timing are proven by measurements first; pixels are the final evidence of what the viewer actually sees. Repeat this loop at least twice.

You know what the code is meant to draw, so you will tend to see it in the frame even when it is not there. Read every still in two steps:

- **Cold read first.** Describe the image as a stranger would, without thinking of the code: what is the main subject, could someone name it within a second, how large is it, what is the brightest and most contrasting thing, what can be read. Write that description down.
- **Then compare** it with the brief. Every required object must show up in the cold read. If the brief says "koi" and the cold read says "a dark arrow-shaped blob", the koi is not there yet, whatever the code is meant to draw.
- **Measure, do not estimate:** the subject's bounding box at key moments (at least about 1/3 of the frame height unless the brief wants it small), the smallest text height in pixels (at least about 28 px at 1080p), and whether the hero effect is brighter or more contrasting than the background details around it.
- **If the host's image tool errors on the stills**, read the raw error before touching the image. A 400 `invalid_request_error` such as `The supported API model names are deepseek-flash, deepseek-v4-pro, but you passed <other-model>` means the host's vision model name does not match the endpoint serving it — the picture is fine, and the generic "try a smaller JPEG/PNG" hint in the tool's `Analysis:` line is misleading. Then follow these **hard rules** — they are not suggestions, and breaking them has stalled a run for 16 minutes (40 wasted tool calls in a subagent that tried to repair the host's vision config):
  1. **One probe, then stop.** After the first vision error, make at most ONE alternative attempt (the host's native file read on the image, if the active model is multimodal). Still failing → stop probing. Never retry the same call, never shrink/re-encode images, never test other model names.
  2. **Do not touch the host.** Never edit host config, credentials or `.env`, never grep the host's source/installed packages or caches to hunt for another vision model, never re-route the session model. Record the error text verbatim in `VERIFY.md` under "Visual read replaced" and move on.
  3. **Never delegate image reading.** Do not spawn a subagent (delegate_task / task tool) to "look at" or "describe" a still: a subagent has none of this skill's context and will burn the run trying to fix the host. If a subagent is unavoidable for another job, its prompt must carry this sentence: "If you cannot view an image, reply 'cannot read image' and stop immediately — do not investigate or modify the host environment."
  4. **Switch to pixel verification at once.** Run `python "$SKILL_DIR/scripts/pixel_audit.py" checks.json --project . --json build/pixel_audit.json` (numpy + PIL, no browser; see its docstring for the spec schema: palette colours, `color_present`/`color_absent`, `bbox` with `min_height_frac`/`safe_margin`, `region_coverage`, `band_bright` for caption bands and ghost residue; `"video"` + `"time"` samples the decoded MP4 via ffmpeg). Derive the expected geometry from the animation's own formulas (e.g. progressive-reveal extent = smoothstep value × width, spike top_y = baseline − height, lane y-mean = lane center), and mask each palette colour by sum-of-channel-distance < tolerance. Note that accent-coloured labels share the subject's palette — tighten `tolerance` or add `inside` / `region_coverage` so a label does not inflate the bbox. Cite the measured-vs-expected numbers in `VERIFY.md` and state that the visual read was replaced by pixel verification.

0. **Data audit before pixels.** Run `node "$SKILL_DIR/scripts/text_audit.mjs" . --times 1.0,2.5,4.5,6.2,9.0,11.8,14.5 --safe 24 --min-size 24 --forbid "part of old title,4.7,46;part of caption 5,42.2,46"` — pass an explicit `--times` list covering every caption window, transition midpoint and end-card moment; a bare `--step` can audit a single timestamp and silently under-check (observed: `--step 0.5` → "checked 1 timestamps"). It hooks `CanvasRenderingContext2D.fillText` (measured with `measureText`) and reads DOM text nodes, so it works on pure-Canvas pages. Because it reads the DOM too, a preview player or debug HUD built in HTML is audited as if it were part of the film (its 14 px "play" label becomes a size/bounds defect): mark such chrome `data-audit-ignore` or pass `--ignore-dom "#player"`. A control bar styled with `display:flex` also overrides the `hidden` attribute — add `#player[hidden]{display:none}` or it stays in the audited DOM. It flags text overlaps (intersection >= 10x10 px, catches even 3% overlaps between small boxes), off-canvas labels, undersized text and **forbidden text still visible** in a time window (`--forbid "substr,t0,t1;..."`), in seconds and without rendering. Also enforce math/closure bounds via `page.evaluate` (e.g. sample 300 `t` values to verify `min(chain x) >= 0`, `wave max x <= XW`, peak amplitude within tolerance). Iterate to 0 issues before full renders; cite the result in `VERIFY.md`.
1. **Stills first.** Render the few moments that carry the most risk (the brief usually names them) plus **transition midpoints** (title-to-scene handoff, scene changes, end-card onset) — one frame each via `capture.mjs . --start <frame> --frames 1 --out build/stillN.mp4` then `ffmpeg -i build/stillN.mp4 -frames:v 1 build/stillN.jpg` (frame index = t × fps); view them directly (or run `pixel_audit.py` when the host cannot see images — rule 4 above), and fix the problems before rendering the whole film.
2. **Contact sheet.** After a full render: `sh "$SKILL_DIR/scripts/contact_sheet.sh" out/video.mp4 out/sheet.jpg 1` (one frame per second; use 2 s steps and 8 columns for films over a minute) and read it end to end: composition, readability, continuity, empty or broken frames, and for long films whether sections look alike.
3. **Action strips.** For every key action (a collision, a morph, a catch, a reveal), extract frames 0.1–0.2 s apart around it. Stills hide teleports, pops and sliding; strips show them.
4. **Watch at normal speed.** Then name the weakest moment, fix it, re-render, compare both versions and keep the better one.
5. **Prevent double-exposure and ghost layers.** (a) If an outgoing title fades out while an incoming scene fades in, their text and graphics superimpose ("double title" over the chart) even when stills at rest look fine. Sequence them (`TITLE_OUT` + fade duration ≤ `SCENE_IN`) rather than overlapping, and verify with a still inside the overlap plus `text_audit` `--forbid` on the old title's text after `t_end`. (b) End cards drawn over a partially-transparent overlay let underlying subtitles and waveforms read through: fade scene & captions to 0 BEFORE the end card starts (multiply an alpha factor `1 - smooth(ramp(t, tOut, dur))` into the scene draw), then draw the end card on a clean dark veil. Remember caption `t1` values often mark the *start* of fade-out — give them `t1 + fadeDur` margin (e.g. `t1=41.90`, `fadeDur=0.26` → forbidden from `t=42.2`, not `t=41.9`). Put explicit "must not appear" windows (`--forbid` / `--forbid` in `text_audit`) for title and captions over the end card and verify with a pixel count in the caption band (~0 bright pixels) on the decoded MP4.
6. **Avoid dead holds on title and end cards.** If `check_video.sh` or `freezedetect` flags title or end-card stretches as frozen, either make them deliberate with subtle deterministic motion (slowly drifting soft glows, a few dozen low-alpha rising particles, a breathing accent line) or document them as intentional. Ambient layers must be cheap: pre-render radial-gradient glow sprites to small offscreen canvases once and `drawImage` them per frame — building full-screen `createRadialGradient` gradients every frame drops render throughput to >1.3 s/frame.

Readability rule of thumb: after a text finishes animating in, hold it about `letters / 15 + 1.5` s (English) or `characters / 4.5 + 1.5` s (Chinese); a title card at least 2 s in a short film. Never shrink text below about 28 px at 1080p to make it fit.

## 6. Verify before delivery

Run `sh "$SKILL_DIR/scripts/check_video.sh" out/final.mp4 1920 1080 30 10 15` (add `1` or `0` at the end to require or forbid an audio stream). It reports resolution, fps, duration, frame count, codec, pixel format, audio streams and their length, black segments and frozen segments, and fails on mismatches. Then go through `SPEC.md` line by line against the actual frames and write `VERIFY.md`: each must-have, pass/fail, and the timestamp or still that shows it. Do not write "checked" for anything you did not look at.

Gate exit-code and tolerance gotchas:
- `sync_check` only exits non-zero when **more than 10%** of listed events are bad. With 4 events, 1 bad (`3/4`) still **exits 0** — never rely on exit code alone; read every row for `MISSING` or offsets > 1 frame.
- `check_video` freeze warnings (`warn frozen ...`) do not fail the gate either; read `freezedetect` output directly when static holds matter.
- Always run `audio_check` and `sync_check` on the **final muxed MP4** (after AAC encoding), not only on the pre-encode WAV.

Evidence in `VERIFY.md` is what the pixels show, not what the code does. "Pavilion mid-slope, drawn by `draw_pavilion()`" is not evidence. "t=38 s still: a small roofed pavilion is visible at about (820, 410), about 60 px tall" is. If the pixels do not show a must-have clearly, mark it FAIL and fix it, or list it as a known gap.

## 7. Failures seen most often

| Symptom | Cause | Fix |
|---|---|---|
| Video plays too fast or jitters | Animation driven by wall clock or rAF during capture | Drive everything from `t` |
| First frames blank or fonts wrong | Captured before fonts/images loaded | Set `READY` after `document.fonts.ready` and image decode |
| Particles or textures shimmer | Randomness re-drawn every frame | Seed once, store per-object values |
| Subject too small or pushed to an edge | Never checked stills at final size | Subject ≥ 1/3 frame height at key moments |
| Subject not recognizable (a koi that reads as a leaf, a mountain that is a triangle) | Shape built from primitives and judged against intent | Cold read (section 5); design the silhouette first and check it at thumbnail size |
| Hero effect weak (tiny, dim fireworks; reflections brighter than the bursts) | Background details compete with the subject | Make the subject the highest-contrast element; dim the rest |
| Hours lost reconstructing a pattern or constant | Recalled from memory and debugged by trial | Timebox (section 1); use reference data in the craft guides |
| Text overlaps or leaves the frame | Positions estimated, not measured | Measure text boxes with the real font; keep a 5% safe margin |
| Duration or fps off by a few frames | Rounding or a CSS/GSAP duration mismatch | Frame count = round(dur × fps); check with `check_video.sh` |
| Invented claims on screen | Copy written from memory | Only the strings in `SPEC.md` |
| Narration overlaps next caption or runs past end card | Timeline locked before measuring TTS | Run `tts.py` then `scripts/narration_windows.py`; derive DUR and caption windows from measured speech |
| Title ghosts over scene during fade / captions under end card | Overlapping fades, or translucent overlay on unhidden captions | Sequence fade-out before fade-in; fade scene/captions to 0 before end card; `text_audit --forbid` + pixel check |
| `check_video` / `freezedetect` flags title or end card as frozen | Static hold with zero pixel change | Add subtle ambient motion (pre-rendered glow sprites, rising particles); verify on partial spans before full render |
| `sync_check` prints `MISSING` yet exits 0 | Only >10% of events count as failure | Read table rows; check `exit=$?`; use `"silent": true` in `events.json` for soft background cues you don't require |
| `edge-tts` fails with `DNS server returned general failure` while `curl` works | `aiodns` async resolver bug in this Python env | `python -m pip uninstall -y aiodns` (falls back to thread-based `socket.getaddrinfo`); do not edit system DNS |
| JPEG-frame render produces `yuvj420p` and fails `check_video` | Image2pipe tags JPEG as full-range YUV | Bundled `capture.mjs` already forces `scale=in_range=pc:out_range=tv,format=yuv420p`; keep `-pix_fmt yuv420p` on custom encoders |
| Full render costs minutes even after a 1-line fix | Re-rendering whole film from scratch | `capture.mjs --start N --frames M` on affected span, then `ffmpeg -f concat -safe 0 -i list.txt -c copy` |
| Run stalls right after the first stills; agent greps host config/source or spawns a subagent to "look at the image" | Vision tool rejected the host model name; model tried to repair the host or delegate seeing | §5 hard rules: one probe → `scripts/pixel_audit.py`; never edit host config, never delegate image reading |

## 8. Long films (1–2 minutes)

- **Plan the structure before coding.** Write `STRUCTURE.md`: the sections or movements in order, what each one shows and changes, roughly how long each takes, and how each hands over to the next. Total the estimates against the target length.
- **Every section needs its own visual state** (a new scale, place, palette, camera, density or mechanism) and something meaningful should change at least every few seconds. The typical failure of a long code film is one effect repeated for two minutes.
- **Vary the pace:** a hook early, the main content in the middle with at least one acceleration and one breathing pause, a clear ending that echoes the opening.
- **Continuity:** keep one world, one palette logic and one type system across sections; transitions grow out of shared shapes or motion rather than generic fades.
- **Work in passes:** get a rough full-length cut early (simple shapes, real timing), then refine section by section. Re-render only the sections you changed (chunks) and re-join.
- **Review budget:** check stills from every section, not just the opening. Watch the whole film at least twice before delivery.

## 9. Seamless loops

When the brief asks for a loop, make every animated quantity periodic with a period that divides the loop length (rotations, oscillations, noise offsets, camera paths, overlay grain). Frame `N` would equal frame `0`; render frames `0 … N-1`. Check by playing the end into the start and by comparing the last and first frames: they must be consecutive states, not duplicates. Simulations that must loop are designed on the loop period from the start (see [`references/simulations-and-generative.md`](references/simulations-and-generative.md)).

## 10. Sound

- The brief says whether the film has sound and what kind (narration, voiceover, music, effects, ambience, sonification). When it says nothing, a film usually benefits from music and effects; choose a sound plan that fits and state it in `SPEC.md`. When it asks for sound, plan and build it with [`references/sound-design-and-narration.md`](references/sound-design-and-narration.md); for music-led films also [`references/music-and-beat-sync.md`](references/music-and-beat-sync.md). When it says no audio, deliver no audio stream.
- Sound is built from the same timeline as the picture: export the animation's events and state, then synthesize and place sounds from them. Never hand-type a second timing list. If narration drives timing, `tts.py` and `scripts/narration_windows.py` run BEFORE locking `DUR` and caption windows; share one timing module/JSON between the page and `audio/build_audio.py` (put `const AT = ...` and `const CAPS = ...` in one place or generate `audio/timeline.json` and read it in the page) so a caption-window tweak never drifts from the narration placement.
- Deliver stereo AAC at 48 kHz, exactly as long as the video, mastered to about −16 to −14 LUFS with true peak ≤ −1 dBTP, and check it with `scripts/audio_check.sh` and `scripts/sync_check.py`.
- Two-pass `linear=true` loudnorm fails to reach the target when the mix is very peaky, not only when LRA is too wide: if `input_tp - input_i` is large (a sparse mix of taps and quiet pads can sit at −19 LUFS with −3 dBTP), the linear gain needed for −14 LUFS would push true peak past −1.5. Read both numbers from the first pass, then use dynamic loudnorm (drop the `measured_*`/`linear=true` arguments) once LRA is comfortably under the target; dynamic mode pumps only long quiet beds, which a short explainer does not have.
- Measure narration onsets on the **final muxed mix**, never on the isolated TTS stem: once voice shares a buffer with music and effects, the energy onset moves by 50–100 ms and a hand-computed `at + onset` places the event table off by a frame or two. If a line lands late, move its placement and re-export `events.json`; do not nudge the event time to match a late sound.

## 11. Assets, fonts and tools

- Supplied assets are used as given: no recolouring, stretching or redrawing of logos; UI rebuilt in code must match the screenshots; photos stay photographic.
- Prefer the tools and fonts that are already installed; check fonts with `fc-list`. Use fonts from the environment or from the project's `assets/` (install others only if you may, and respect their licences); check that every glyph renders (no tofu boxes, especially for Chinese).
- The picture is made by code. Use image or video generation models, stock footage or downloaded artwork only when the user asks for them or supplies them.

### Video assets inside the film

When the brief supplies video clips to show inside the film (in a card, a screen, a wall of tiles):

- **Probe first:** `ffprobe` each clip for size, fps, duration and audio. Write in `SPEC.md` which window of which clip appears where (clip in/out time, film start time, speed, size on screen).
- **Do not play `<video>` elements during capture.** Seeking a video in headless Chromium is asynchronous, slow and may show the wrong or a blank frame. Extract each window to an image sequence first, at the film's fps and the size it is shown at:
  `ffmpeg -ss IN -t DUR -i assets/clip.mp4 -vf "fps=30,scale=1280:720" -q:v 3 build/clips/clip/%04d.jpg`
  Preload the images before `READY`. In `seek(t)`, draw frame `floor((t - start) * fps)`, clamped to the window, so frame `i` of the film always shows the same clip frame. Several tiles of the same clip can reuse one sequence with different offsets.
- If the clip's fps differs from the film's, let `fps=` in the extraction resample it; never change the speed by dropping or repeating frames by hand.
- Many large tiles can exhaust memory: extract small sizes for small tiles, and count the images before loading (frames × tiles).
- For Node canvas or Python renderers, the same idea applies: load the extracted frames, or read them on the fly with one ffmpeg process per clip piping raw frames.
- **Clip audio** is ignored unless the brief asks for it. If it does, extract the same window with ffmpeg (`-ss IN -t DUR -vn`) and mix it as its own stem, aligned to the film start time.
- **Check:** at two or three times per clip, put the film frame next to the source frame extracted straight from the asset at the matching clip time; they must show the same moment (same content, not shifted by a few frames, not mirrored or stretched).
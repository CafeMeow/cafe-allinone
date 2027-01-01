#!/usr/bin/env python3
"""Turn TTS measurements (timing.json from tts.py) into subtitle windows, clip placements and a
recommended film duration BEFORE you lock the timeline / render — so speech never overruns captions.

usage:
  python3 narration_windows.py build/vo/timing.json --starts 5.60,14.32,20.52,28.52,38.60 \
      [--in 0.08] [--out-pad 0.30] [--tail 3.8] [--dur 46] [--json build/caps.json]

For each line i: speech occupies [starts[i], starts[i] + (offset-onset)] inside its clip, so the
clip must be placed at AT_i = starts[i] - onset_i, and its subtitle shown from speech_start - in_pad
to speech_end + out_pad (fades inside that window). Recommended DUR = last speech end + tail,
rounded up to a whole number of seconds, unless --dur is given (then check everything fits).
"""
import json
import math
import sys

args = sys.argv[1:]
if len(args) < 1:
    sys.exit(__doc__)
tj = json.load(open(args[0], encoding="utf-8"))


def opt(name, default):
    if name in args:
        i = args.index(name)
        if i + 1 < len(args) and not args[i + 1].startswith("--"):
            return args[i + 1]
        return True
    return default


lines = tj["lines"]
starts_raw = opt("--starts", None)
starts = [float(x) for x in starts_raw.split(",")] if starts_raw and starts_raw is not True else None
if starts is None:
    raise SystemExit("give --starts (comma-separated speech start times on the film timeline, one per line)")
if len(starts) != len(lines):
    raise SystemExit(f"--starts has {len(starts)} values but timing.json has {len(lines)} lines")

pin, pout = float(opt("--in", 0.08)), float(opt("--out-pad", 0.30))
tail = float(opt("--tail", 3.8))
caps, at_map, notes = [], {}, []
last_end = 0.0
for i, (ln, st) in enumerate(zip(lines, starts)):
    onset, off = float(ln["onset"]), float(ln["offset"])
    end = st + (off - onset)
    c0, c1 = round(st - pin, 2), round(end + pout, 2)
    at_map[ln["id"]] = round(st - onset, 3)
    caps.append([c0, c1, ln.get("show", ln["say"])])
    if i > 0:
        gap = st - last_end
        notes.append(f"gap after {lines[i-1]['id']}: {gap:.2f}s" + ("  <-- tight (<0.25s)" if gap < 0.25 else ""))
        prev_c1 = caps[-2][1]
        if c0 < prev_c1 + 0.15:
            notes.append(f"  WARNING: caption {lines[i]['id']} fades in ({c0}s) before previous fades out ({prev_c1}s)")
    last_end = end

suggested = float(opt("--dur", 0) or 0) or math.ceil(last_end + tail)
cur_dur = float(opt("--dur", 0) or 0)
if cur_dur and cur_dur < last_end + 1.0:
    notes.append(f"WARNING: --dur {cur_dur}s leaves only {cur_dur - last_end:.2f}s after the last line's speech ends (need ≥1s for ending)")

print(f"{'id':6s} {'clip@':>7s} {'speech':>15s} {'caption window':>20s}  show")
for (ln, st), (c0, c1, sh) in zip(zip(lines, starts), caps):
    print(f"{ln['id']:6s} {at_map[ln['id']]:7.2f} {st:7.2f}-{st+(ln['offset']-ln['onset']):6.2f} {c0:8.2f}-{c1:8.2f}   {sh[:40]}")
print("gap check:", "; ".join(notes) if notes else "OK")
rec = math.ceil(last_end + tail)
print(f"recommended DUR = {rec:.0f}s (last speech end {last_end:.2f}s + {tail}s tail)" + (f", chosen {cur_dur:.0f}s OK" if cur_dur >= rec else (f", --dur {cur_dur:.0f}s is shorter by {rec-cur_dur:.1f}s" if cur_dur else "")))
out = {"DUR": (cur_dur or rec), "recommended_DUR": rec, "AT": at_map, "CAPS": caps, "notes": notes}
if opt("--json", None) and opt("--json", None) is not True:
    p = opt("--json", None)
    json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("wrote", p)

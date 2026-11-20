# ffmpeg audio mixing — pitfalls and a known-good jingle graph

## Pitfalls (each cost a failed run; the mechanism is the rule)

1. **Filter labels vs stream specifiers.** In `-filter_complex`, a label like `[v]` is parsed as a stream specifier (video), not a label → "Stream specifier 'v' matches no streams" / "Error binding filtergraph inputs/outputs". Rule: never use single letters that are stream specifiers (`a`, `v`, `s`, `d`) as labels — use `[vox]`, `[bedd]`, `[intr]`, `[outr]`, `[aout]`.
2. **`adelay=0|0` is invalid** ("Error binding…" at parse). For a no-delay branch use `anull`.
3. **`amix=duration=first` ends at the shortest input.** Put the longest stream (the music bed) FIRST in the amix input list, or trim the bed with `atrim`/`-t` on the output instead.
4. **Sample rates must match before amix/sidechain** — insert `aresample=44100` on every input branch; mismatched rates fail at binding.
5. **`sine=`, `lowpass=f=`, `bandpass=f=` do not evaluate `t` per sample** — frequency options are static or per-frame, so `f=300+6000*t/1.6` fails to parse. Sweeps/noise envelopes: use `aevalsrc` with proper functions (`lt(t,1.6)` instead of `t<1.6`) or — more robust — synthesize SFX in numpy and write WAV with soundfile.
6. **`-t` on the output trims the mix**, but the graph itself ends when inputs end — trim the bed with `atrim=0:T` inside the graph and keep `-t T` as a safety.

## Known-good jingle graph (from ~/RadioArmageddonFM/jingle_build.py)

```
[1:a]atrim=0:T,aresample=44100,asetpts=PTS-STARTPTS[bed];
[2:a]aresample=44100,adelay=<voice_at_ms>|<voice_at_ms>[vox];
[bed][vox]sidechaincompress=threshold=0.02:ratio=3:attack=10:release=250[bedd];
[3:a]aresample=44100,anull[intr];
[4:a]aresample=44100,adelay=<outro_ms>|<outro_ms>[outr];
[bedd][intr][vox][outr]amix=inputs=4:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5[aout]
```
with inputs `-i bed -i bed -i voice.wav -i riser.wav -i impact.wav -map [aout] -t T`.

Layout: T = 2 × voice duration; `voice_at = 1 bar`; `outro_at = T − 1 bar`; bar = 60/bpm*4.

## SFX in numpy (riser / impact)

- Riser (1 bar): white/pink noise band-passed with a center frequency sweeping 300→6000 Hz (short-window FFT filtering), plus an upward sine sweep `sin(2π(150t + 300t²/bar))` and a 55 Hz sub; envelope = 5% attack, 20% release.
- Impact (last bar, ≤1.2 s): `0.9·sin(2π(160·e^(−3t/d)+40)·t)·e^(−2.5t/d)` kick + decaying noise burst + one 60 ms echo tap at 0.5.
- Write with `soundfile` as float32 WAV, 44100 Hz — no ffmpeg expression parser involved.

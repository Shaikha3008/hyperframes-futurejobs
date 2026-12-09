# Dramatic cut (MoneyPrinterTurbo)

A 1:41 trailer-style cut of the five-functions film, assembled with
[MoneyPrinterTurbo](https://github.com/Shaikha3008/MoneyPrinterTurbo) from local materials.

1. `lines.tsv`: the narration, one line per row (Kokoro `af_heart`, speed 0.88, via `hyperframes tts`).
2. `shots.py`: builds the 24 shots in edit order (title cards, pushes on the plates, the Blender
   footage and segments of the five-functions render), each timed to its line.
3. `trailer_score.py`: synthesises the trailer score (braams, ticking build, driving ostinato,
   hits on every cut, final chord) and mixes it under the narration with ducking.
4. MoneyPrinterTurbo assembles the shots in order against the mixed audio:

```bash
python cli.py --video-subject "The 2050 Institute" --video-script "<narration>" \
  --video-source local --video-materials "<shots/00.mp4,...,shots/23.mp4>" --video-aspect 16:9 \
  --video-concat-mode sequential --video-clip-duration 11 --custom-audio-file mix.wav \
  --bgm-type none --no-subtitle-enabled --n-threads 4
```

The final file is loudness-normalised to -14 LUFS. Paths in the scripts point at the session scratchpad.

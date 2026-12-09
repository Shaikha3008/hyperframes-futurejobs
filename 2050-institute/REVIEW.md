# The 2050 Institute — review and delivery note

## What was built

Two linear 2-minute cuts of the branching script, 1920×1080, 30 fps, English narration with bilingual signage:

| Cut | Root file | Render |
| --- | --- | --- |
| Path A — Climate Retrofitter | `index.html` | `renders/2050-Institute_Path-A_Climate-Retrofitter.mp4` |
| Path B — Care Technologist | `variants/care-technologist.html` | `renders/2050-Institute_Path-B_Care-Technologist.mp4` |

Both cuts share the opening (0–50 s), the Future Career Kit scene and the closing. Only the
branch scenes differ. The shared `choose` scene takes a `pick` variable, and `kit` takes its module
texts as variables, so the two roots mount the same files with different values.

| Time | Scene file | Script beat |
| --- | --- | --- |
| 0–12 s | `arrival.html` | Arrival: plaza, bilingual signage, question title, zoom through the door |
| 12–27 s | `gallery.html` | Future Jobs Gallery: the seven inspiration roles plus three illustrative roles |
| 27–43 s | `intel.html` | Living intelligence: signals → engine → professions → capability helix → validated |
| 43–50 s | `choose.html` | Two portals, with a hold where the audience can vote |
| 50–65 s | `a-match.html` / `b-match.html` | Discover and match: the profession's world, consented profile, capability DNA |
| 65–83 s | `kit.html` | Future Career Kit: five modules, proposed partners, two modules updating |
| 83–105 s | `a-become.html` / `b-become.html` | Learn → Practise → Demonstrate → Transition, the year moves on, the result |
| 105–120 s | `closing.html` | New visitors and new profiles, the institute at dusk, end card |

## Creative calls

- **Look:** an architectural presentation drawing rather than photoreal CGI. Ivory stone, deep-teal
  interface planes and gold accents, following the script's direction and the concept palette.
  Type is IBM Plex Sans and IBM Plex Sans Arabic, shipped in `assets/fonts/`.
- **The graduate** is a young Emirati woman, seen from behind in an abaya and sheila, and she is the
  same figure in both cuts. Other figures are a researcher and an older resident in kandura and a
  researcher in a sand abaya.
- **Capability DNA** is drawn as a digital double helix of dots and rungs (strengths in teal, gaps in
  gold). It never suggests genetic testing.
- **Honesty markers** are on screen. Partner tiles read "Proposed learning partners · To be confirmed
  with each partner". Fit scores read "Illustrative score". The thermal readouts are marked
  "Illustrative". The end card says "Concept proposal for discussion · Partners, programmes and
  outcomes shown are illustrative". Partners appear only as text: no real logos are used.
- **Timing:** the kit scene is 18 s and the "become" scene is 22 s (the script has 20/20), so the
  payoff image has room to land. Each cut is still exactly 120 s.
- **Arabic job titles** are proposed translations, as the script notes. Have them checked before
  external use.

## What was measured and what was looked at

- `hyperframes lint`: 0 errors and 0 warnings across all scenes, including the Path B scenes.
- `hyperframes check` (24 samples) passes for both cuts. The warnings left in are deliberate:
  - The building signage is drawn "unlit" (low contrast) for its first 2.6 s, then it lights up.
  - The year counter rolls 2027 → 2031 at 0.1 s per year, so the middle years are under the read
    floor. 2031 holds for 0.6 s.
  - A researcher figure in the intelligence scene runs past the bottom of the frame on purpose.
- Contact sheets were reviewed for every scene in both cuts. Fixes made after review: the title
  collided with the canopy during the push, montage frames stacked, the consent card was too small
  and too brief, kit modules were visible outside the case, gold text failed contrast on light
  grounds, the kit had a dead stretch, and a toggle overlapped its label.
- **Rendered files:** both are 120.0 s, 1920×1080, H.264 + AAC, about 27 MB each. Measured loudness
  is −18.6 LUFS integrated with a −1.2 dBFS peak: no clipping, and slightly quiet for social but fine
  for a meeting-room screen.
- **Sound** was measured, not heard. Voice is local Kokoro TTS (voice `af_heart`, speed 0.95), and
  scenes are cued to sentence pauses found with FFmpeg. Sound effects are from the bundled Pixabay set.

## Known gaps / next steps

1. **No music bed.** No music source was reachable from this environment (no HeyGen sign-in, and
   the music catalogues were blocked). Add a calm atmospheric track that builds toward the ending
   (script direction) as an `<audio>` clip at about 0.14 volume under the voice.
2. **Voiceover is synthetic.** For a leadership screening, re-record with a professional voice using
   the same lines (`assets/voice/*.wav` are the timing reference).
3. **Interactive version.** The script asks for an interactive selection. The `choose` scene already
   holds for about 2 s on both portals. A clickable player could play `0–50 s`, then jump to either
   branch. The `/slideshow` skill could build this as a branching deck that embeds the two clips.
4. **Weakest shot:** the "2031" year card is a plain number on ivory. With more time it would carry
   over the neighbourhood map from the match scene.

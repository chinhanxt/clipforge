# Prompts = the skills the language model reads

ClipForge splits the AI work into small tasks so a weaker model (agy) can do them as well as Claude.
The code does everything that needs exact numbers: clip boundaries, lengths, overlaps, template choice.
The model only judges and writes.

| File | Model does | Code then does |
|---|---|---|
| `rank_auto.md` (default, any topic) · presets `rank_podcast.md` / `rank_gaming.md` / `rank_sports.md` | picks candidate ids, gives a 0-100 score and a tone | keeps the candidate's own times, drops overlaps, maps tone -> caption/hook template |
| `copy.md` | title, hook, caption, reason, topic for up to 4 clips | checks length, hashtags, Vietnamese diacritics; one retry with the error list |
| `direct.md` | style, hook, graphics and effects with the word they sit on, what to cut | checks every template's fields, spacing and count; refuses numbers nobody says; falls back to a plain cut |
| `clone.md` | describes a reference video's look from measurements and frames | writes a style file from known blocks, fonts and safe ranges |
| `voiceover.md` | a short narration for a clip without speech | speaks it, fits it into the clip |
| `translate.md` | subtitle lines one-for-one, all clips in one call | checks the line count per clip; a clip that comes back wrong keeps its original subtitles |

Variables look like `{{name}}` and are filled in by `clipforge/pipeline/judge.py`.

Which model does which task: the AI page, or docs/PROVIDERS.md.

Tune a skill: edit the .md file, then measure it on real jobs before trusting it:

    .venv/bin/python -m clipforge.eval --llm agy --job <job_id>

Good edits for weak models: a clearer example, a shorter rule, a checklist line for the mistake it keeps making
(look at `errors` in the eval report). Keep the JSON shape unchanged; the validators in judge.py expect it.

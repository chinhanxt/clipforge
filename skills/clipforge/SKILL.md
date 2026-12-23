---
name: clipforge
description: Turn long videos into finished vertical clips with ClipForge and edit them - pick moments, restyle, fix hooks and captions, add graphics and effects, cut words, check, export, schedule. Use when the user mentions ClipForge, shorts or clips from a video, or gives a clip id (clip_...).
---

# ClipForge

ClipForge runs at http://127.0.0.1:7860. Use its MCP tools (`clipforge mcp`, or HTTP at `/mcp`). If they are missing: `claude mcp add clipforge -- <repo>/clipforge.sh mcp`. If the server is off: `<repo>/run.sh`.

## Make clips
1. `make_clips` with the link or file path. It is queued; `list_jobs` shows progress. Do not poll faster than every 30 s.
2. `list_clips` with the job id. Scores are 0-100; 80 and up are worth posting.

## Edit a clip
1. `get_clip` first: numbered words, items with ids, zones, problems found.
2. `edit_clip` with every change of one request in one call: it becomes one version the user can undo. The tool lists all operations.
3. `look_at_clip` at the seconds you changed. Never say it looks right without looking.
4. `check_clip`, fix what it reports.
5. `render_clip` only when the user wants the file; edits show in the browser at once.

`list_templates` gives each block's props. `redirect_clip` asks the director for a whole new cut. `restore_version` goes back.

## Taste
- The hook is on screen from the first frame, 3-8 words, and says something the clip delivers.
- One graphic about every 7 seconds, on the word it illustrates. A graphic repeats what is said; never invent a number or a quote.
- No repeated zooming in and out: at most one slow push in a clip.
- Text must not cover a face, the game's own display or another text. `look_at_clip` shows it.
- Cut on silence, never inside a word or before the punchline.

## Asks the user first
`schedule_posts`, `send_to_drive` and `set_autopilot` reach outside this computer. Call them only when the user asked for exactly that, with the channel and time confirmed.

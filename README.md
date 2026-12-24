<div align="center">

<img src="docs/images/logo.svg" width="84" alt="">

# ClipForge

**Long videos in. Finished vertical clips out.**

Templates do the design, AI only chooses and fills them in,<br>so every clip looks made on purpose and renders the same every time.

[![tests](https://github.com/chinhanxt/clipforge/actions/workflows/tests.yml/badge.svg)](https://github.com/chinhanxt/clipforge/actions/workflows/tests.yml)
[![license](https://img.shields.io/badge/license-MIT-1a73e8)](LICENSE)
![python](https://img.shields.io/badge/python-3.12-1a73e8)
![platform](https://img.shields.io/badge/platform-Linux-1a73e8)
![mcp](https://img.shields.io/badge/MCP-21_tools-1a73e8)

[Quick start](#quick-start) · [Features](#features) · [How it works](#how-it-works) · [Templates](#templates) · [Docs](#documentation) · [Tiếng Việt](README.vi.md)

<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/studio-dark.webp">
  <img src="docs/images/studio.webp" width="100%" alt="The ClipForge studio: chat on the left, live preview in the middle, template settings on the right, timeline below">
</picture>

</div>

## Why

Most clip tools ask an AI to design every video from scratch. The result is slow, different every time, and hard to fix.

ClipForge splits the work. **Code** finds cuts, faces, silence and loudness. **AI** reads the transcript, picks the moment, and decides which template says it best. **116 hand-made templates** draw it. You get a project you can open, edit by hand or by chat, and export again with exactly the same picture.

It runs on your own computer, with the AI accounts you already have.

## Features

<table>
<tr>
<td width="50%" valign="top">
<img src="docs/images/bank.webp" alt="Template library">
<h3>116 templates, 12 styles</h3>
Hooks, captions, graphics, frames, transitions and 55 effects, all playing live. Drop in a folder and it becomes a new template.
</td>
<td width="50%" valign="top">
<img src="docs/images/library.webp" alt="Clip library">
<h3>Clips scored and sorted</h3>
Every moment gets a score with the reason behind it: loudness, reactions, and where viewers replayed.
</td>
</tr>
<tr>
<td valign="top">
<img src="docs/images/chat.webp" alt="Chat with Claude">
<h3>Just ask</h3>
Tell Claude what you want in plain words. It finds clips, edits them, looks at the frames and exports. Every step is shown.
</td>
<td valign="top">
<img src="docs/images/queue.webp" alt="Work queue">
<h3>A queue that keeps going</h3>
Line up several long videos. They run one after another, with live progress for each step.
</td>
</tr>
<tr>
<td valign="top">
<img src="docs/images/ai.webp" alt="AI patch bay">
<h3>Plug in any AI</h3>
Drag a cable from a task to a model. Claude, Codex, Gemini, Grok, Antigravity or any OpenAI-style server. When one runs out, the next takes over.
</td>
<td valign="top">
<img src="docs/images/accounts.webp" alt="Accounts">
<h3>Several accounts each</h3>
Sign in from the browser or paste an API key. Accounts stay in separate folders on your machine, never in git.
</td>
</tr>
<tr>
<td valign="top">
<img src="docs/images/autopilot.webp" alt="Autopilot">
<h3>Autopilot</h3>
Watches your sources, cuts, designs, checks its own work, then keeps, uploads or schedules what passes. Off until you turn it on.
</td>
<td valign="top">
<img src="docs/images/schedule.webp" alt="Posting schedule">
<h3>Schedule</h3>
Pick clips, a day and a gap. See the week before you commit. Nothing is posted without your say.
</td>
</tr>
</table>

**And also:** edit by selecting words · every change is a version you can go back to · learn a style from any video · translated captions · narration for clips without speech · silence removal · light and dark interface.

## Quick start

| You need | |
|---|---|
| System | Linux with Python 3.12, FFmpeg, Node 22+ and Google Chrome |
| An AI | [Claude Code](https://claude.com/claude-code) signed in is the default. Others are added on the Accounts page |
| NVIDIA card | Optional. Transcription, cut-outs and export are much faster with one |

```bash
git clone https://github.com/chinhanxt/clipforge && cd clipforge
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
./clipforge.sh doctor      # tells you what is missing
./run.sh                   # http://127.0.0.1:7860
```

<img src="docs/images/create.webp" width="100%" alt="Start page: paste a link or drop a file">

Paste a link or drop a file, choose a style or leave it to the AI, press **Tạo clip**. The interface is in Vietnamese; clips can be in any language Whisper understands.

## How it works

```mermaid
flowchart LR
  V[Video] --> T[Transcribe and measure]
  T --> R[AI picks moments]
  R --> D[AI fills templates]
  D --> E[(edit.json)]
  W[Studio] <--> E
  C[Chat] <--> E
  M[MCP] <--> E
  E --> K[Compile]
  K --> P[Live preview]
  K --> X[MP4 export]
```

- **One file is the truth.** The studio, the chat and MCP all change the same `edit.json` through the same operations. Each save is a version.
- **The preview is the export.** Both play the same compiled composition with the same template code.
- **AI answers are checked.** Wrong shape, too long, or a number nobody said: the answer goes back once with the reason, then a plain cut is used instead.
- **Clips are checked too:** cut-off words, covered faces, black frames, frozen picture, loudness.

## Templates

<div align="center"><img src="docs/images/templates.gif" width="100%" alt="Templates playing"></div>

A template is a folder with two files:

```js
// blocks/price-tag/block.js
export default ({html, css, count, ease, prog}) => ({
  css: css`.n { font-size: calc(200px * var(--fit)); white-space: nowrap }`,
  html: p => html`<div class="ctr"><div class="card" data-fit=".45,1" data-box><div class="n dis num">${p.price}</div></div></div>`,
  ready: root => ({ n: root.querySelector('.n') }),
  busy: () => [[0, 1.05]],
  seek(root, t, p, { mem }) { mem.n.textContent = count(p.price, ease.expo(prog(t, .1, .9))); },
});
```

`block.json` next to it says what it is, when to use it and which fields it takes. That is all the AI needs to start using it. Colours and fonts come from the style, so one template fits all twelve. See [docs/BLOCKS.md](docs/BLOCKS.md).

## Command line

```bash
./clipforge.sh make https://youtu.be/... --style volt --clips 5
./clipforge.sh clips                          # what came out
./clipforge.sh render <clip>                  # export again after editing
./clipforge.sh clone-style reference.mp4      # learn a style from a video
./clipforge.sh sheet styles.png volt talk     # contact sheet of styles
```

## Let another AI drive

Everything the web page can do is an MCP tool.

```bash
claude mcp add clipforge -- /path/to/clipforge/clipforge.sh mcp
```

Or connect over HTTP at `http://127.0.0.1:7860/mcp`. Posting, uploading and turning on Autopilot always ask first in the built-in chat. Guidance for agents: [skills/clipforge/SKILL.md](skills/clipforge/SKILL.md).

## Project layout

| | |
|---|---|
| `blocks/` `styles/` | Templates and styles. Your own go in `data/blocks/` and `data/styles/` |
| `engine/` | The stage: plays a composition in the browser and in the export |
| `clipforge/edit/` | Director, compiler, cut-outs, export, quality checks |
| `clipforge/pipeline/` | Download, transcription, signals, choosing moments |
| `clipforge/prompts/` | What the AI is told. Edit and the next call uses it |
| `clipforge/providers.py` `logins.py` | The AI patch bay and its accounts |
| `web/` | The interface: plain modules, no build step |
| `tests/` | A few seconds, no GPU, no network |

## Documentation

- [Write a template](docs/BLOCKS.md) · [Write a style](docs/STYLES.md) · [AI and accounts](docs/PROVIDERS.md) (in Vietnamese)
- [Contributing](CONTRIBUTING.md)

Settings are environment variables (`CLIPFORGE_...` in `clipforge/config.py`) or lines in `data/env`. The server only listens on `127.0.0.1` and refuses requests from other web pages.

<details>
<summary><b>Common questions</b></summary>

**Does my video leave my computer?** The footage stays. The transcript goes to the AI you connected; when a chat or a style lesson needs to look, a few frames go too. Connect a local model and nothing leaves.

**What does it cost?** ClipForge is free. AI runs on your own plan or key.

**No NVIDIA card?** It works, slower.

**YouTube downloads fail?** Update `yt-dlp` first: `.venv/bin/pip install -U yt-dlp`.

</details>

## Use it fairly

Only clip videos you own or may use, and follow the rules of the sites you post to.

## License

[MIT](LICENSE). ClipForge builds on other people's work, credited in [NOTICE](NOTICE), in particular [claude-reel-effects](https://github.com/adamgodigital/claude-reel-effects), whose catalogue inspired the 55 effects.

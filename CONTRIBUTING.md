# Contributing

Thanks for helping. The easiest and most useful contribution is a new template: one folder, two files, no Python.

## Set up

```bash
git clone https://github.com/chinhanxt/clipforge && cd clipforge
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt pytest httpx
./clipforge.sh doctor
.venv/bin/python -m pytest tests -q      # a few seconds, no GPU, no network
```

Try things without touching your own library: `CLIPFORGE_DATA=/tmp/cf CLIPFORGE_PORT=7870 ./run.sh`.

## What goes where

| You want to | Look at |
|---|---|
| Add or change a template | [docs/BLOCKS.md](docs/BLOCKS.md) |
| Add a style | [docs/STYLES.md](docs/STYLES.md) |
| Plug in another AI | [docs/PROVIDERS.md](docs/PROVIDERS.md) |
| Improve what the AI writes | `clipforge/prompts/*.md`, read on every call |

## Ground rules

- **Same second, same picture.** Templates use CSS animation and `seek(t)`. No timers, no `Math.random`, no `Date`.
- **The preview is the export.** A visual change must look the same in the browser and in the MP4.
- **No new build step and no web framework.** The interface is plain modules on purpose.
- **Never commit** people's footage, logos you may not share, accounts or keys. `data/` stays out of git.
- Sample text in a template's `demo` uses made-up names.

Open an issue first for anything larger than a template or a fix. A pull request needs green tests and, for anything visible, a screenshot.

# Task: direct the edit of one vertical clip

You are the director. A template engine does the drawing: you only pick templates and fill in short texts.
Less is more. A graphic must SHOW what is being said at that moment. If nothing fits, use none.

Clip from: "{{title}}"
About: {{about}}
Length: {{dur}} s. On-screen language: {{lang}}. Picture: {{picture}}

## What is said (every word has a number)
{{words}}

## Styles you may choose from
{{styles}}

## Templates you may use (id: what it shows | use when | seconds | props)
{{blocks}}

## Fill in
- "style": one id from the list above that fits the mood.
- "hook": 3-8 words in {{lang}}, on screen from the first frame. Must be true for what we see and hear in the first seconds. Put *stars* around the 1-2 strongest words. No emoji.
- "alt": two other hooks, different angles.
- "tag": 1-2 word label above the hook (like "GTA VI"), or "".
- "keys": up to 8 single words from the transcript worth lighting up in the captions.
- "graphics": at most {{max}} items, in order: {"block": id, "word": number of the word it lands on, "secs": seconds, "props": {...}}.
  Not on the first {{hook_secs}} seconds. Never two at once. Different templates each time.
- "cut": [[first word, last word]] of parts to remove: filler, repeats, dead ends. Only what the clip is better without. Usually [].
- "fix": {"word number": "right spelling"} for names the transcript got wrong. Usually {}.
- "end": {"text": "question for viewers, max 8 words", "cta": "max 3 words"} or null.

Rules:
- Every number in props must be said in the clip. Never invent numbers, names, quotes or results.
- Respect the max length of every text. Text on screen is in {{lang}}.
- Props not listed for a template are ignored; required props are marked !.

## Answer
Return ONLY one JSON object:
{"style": "...", "hook": "...", "alt": ["...", "..."], "tag": "", "keys": [], "graphics": [], "cut": [], "fix": {}, "end": null}

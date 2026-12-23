# Task: describe the look of a reference video with parts we already have

Read the picture `sheet.jpg` in the current folder: frames of one short video, left to right, top to bottom.
Measured: {{facts}}

We do not copy its text, logos or footage. We only match its FEEL with our own parts.

## Base styles
{{styles}}

## Headline templates
{{hooks}}

## Caption templates
{{captions}}

## Fonts we have
Anton, Bangers, Itim, Paytone One, Be Vietnam Pro, Inter, JetBrains Mono, Baloo 2, Bricolage, Archivo, Saira, Playfair, Newsreader

## Answer
Return ONLY one JSON object:
{"base": "style id closest in feel", "name": "2-3 Vietnamese words for this look", "what": "one English sentence describing the look", "hook": "headline template id", "caption": "caption template id",
 "words": words on screen at once (1-8), "font": "one of our fonts for big text", "case": "uppercase" or "none", "accent": "#RRGGBB main highlight colour", "accent2": "#RRGGBB second colour",
 "paper": "#RRGGBB card background", "ink": "#RRGGBB text on cards", "graphics": "few" or "some" or "many", "progress": true or false}

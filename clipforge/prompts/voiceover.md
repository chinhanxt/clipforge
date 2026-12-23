# Task: write a short voice-over for {{count}} vertical clips from "{{title}}"

These clips have almost nobody talking (gameplay, action, scenery), so a narrator voice will be added on top.
For each clip, write what the narrator says, in {{lang}}.

Rules:
- Use EXACTLY about the number of words given for each clip (it must fit the clip length).
- Start with a hook in the first sentence: a question or a surprising line ("Did you know...", "Nobody noticed this...").
- Talk about what the clip shows, using ONLY the facts given below (title, topic, what was said, why it is good).
  Never invent names, numbers, dates or features that are not in the clip info.
- Simple, energetic spoken English. Short sentences. No hashtags, no emoji, no stage directions, no quotes around the text.
- Never talk about the clip itself: no "in this clip", "this video", "nobody talks", "no words needed", "watch with your eyes".
  Talk about the moment, the person, the place, the stakes.
- End on a line that makes people want to watch again or comment.

## Clips
{{clips}}

## Answer
Return ONLY this JSON, one entry per clip id above (no other text):
{"clips": [{"id": <clip id>, "voiceover": "<what the narrator says>"}]}

## Example (clip about a hidden radio station, about 30 words)
{"clips": [{"id": 4, "voiceover": "Did you know there is a radio station you can only hear inside one nightclub? Most players drive right past it. Find it once, and you will never hear the city the same way."}]}

## Checklist before you answer
1. One entry for every clip id listed above.
2. Each voiceover has about the word count asked for that clip.
3. Only facts from the clip info. No hashtags, no emoji.
4. Only the JSON, nothing else.

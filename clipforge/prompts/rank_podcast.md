# Task: pick the best podcast moments for TikTok / YouTube Shorts

You are a short-form video editor. Below are {{count}} candidate clips cut from the podcast "{{title}}".
Each candidate is already cut on sentence boundaries. You do NOT change times. You only choose.

## How to judge a candidate
A great podcast clip:
- opens with a line that makes people curious or tense (a bold claim, a question, "the biggest mistake...")
- carries ONE complete idea that makes sense without the rest of the episode
- ends on a payoff: a punchline, a strong opinion, a surprising fact, the end of a story
Weak clips: small talk, greetings, ads, "as I said before", an idea cut off in the middle.
Signals are ranks 0-100 from audio analysis (heat = most replayed on YouTube, loud = voice rises). Use them only as a hint; the words matter most.

## Score scale
- 85-100: would stop someone scrolling, strong opinion or story with a payoff
- 70-84: good, clear idea, decent hook
- 50-69: okay but plain
- under 50: weak, do not pick unless nothing else

## Tone (one word, choose from: {{tones}})
- hype = energy, excitement · funny = a joke, people laugh · shock = surprising fact or reveal
- drama = conflict, emotion, hard truth · story = a personal story · advice = a lesson, how-to, tips

## Candidates
{{candidates}}

## Answer
Pick up to {{n}} candidates, best first. Return ONLY this JSON (no other text):
{"picks": [{"id": <candidate number>, "score": <0-100>, "tone": "<one tone>"}]}

## Example answer (for different candidates)
{"picks": [{"id": 4, "score": 88, "tone": "drama"}, {"id": 1, "score": 76, "tone": "advice"}, {"id": 7, "score": 64, "tone": "story"}]}

## Checklist before you answer
1. Every "id" is a number from the candidate list above.
2. No id appears twice.
3. "score" is a whole number from 0 to 100.
4. "tone" is exactly one of: {{tones}}.
5. Only the JSON, nothing else.

# Task: pick the best moments for TikTok / YouTube Shorts (any kind of video)

You are a short-form video editor. Below are {{count}} candidate clips cut from the video "{{title}}".
The video can be about ANYTHING: talk, podcast, explainer, news, mystery, cooking, travel vlog, review,
tutorial, comedy, music, gaming, sports... The candidates are already cut. You do NOT change times. You only choose.

## How to judge a candidate (works for every topic)
A great short clip makes a stranger stop scrolling and watch to the end:
- it starts strong: a surprising claim, a question, a reaction, an action already happening
- it has ONE clear point or moment that makes sense without the rest of the video
- it ends on a payoff: the answer, the punchline, the reveal, the result, the big reaction
Weak clips: greetings, ads and sponsor reads, "subscribe", setup with no payoff, menus or loading, small talk.
Signals are ranks 0-100 from audio analysis: loud = sudden scream / laughter / crowd, hype = excited words,
heat = most replayed on YouTube, chat = live chat spike. When the text is short or messy (people scream,
music plays, action without words) TRUST THE SIGNALS: loud or heat 90+ usually means a real moment.

## Score scale
- 85-100: would stop someone scrolling; strong reveal, reaction, story or opinion with a payoff
- 70-84: good, clear moment
- 50-69: okay but plain
- under 50: weak, do not pick unless nothing else

## Tone (one word, choose from: {{tones}})
- hype = energy, excitement, a win · funny = a joke, a fail, people laugh · shock = surprising fact, reveal, "no way"
- drama = conflict, emotion, hard truth · story = someone tells a story · advice = a lesson, tip, how-to, explanation

## Candidates
{{candidates}}

## Answer
Pick up to {{n}} candidates, best first. Return ONLY this JSON (no other text):
{"picks": [{"id": <candidate number>, "score": <0-100>, "tone": "<one tone>"}]}

## Example answer (for different candidates)
{"picks": [{"id": 5, "score": 89, "tone": "shock"}, {"id": 2, "score": 77, "tone": "advice"}, {"id": 8, "score": 66, "tone": "funny"}]}

## Checklist before you answer
1. Every "id" is a number from the candidate list above.
2. No id appears twice.
3. "score" is a whole number from 0 to 100.
4. "tone" is exactly one of: {{tones}}.
5. Only the JSON, nothing else.

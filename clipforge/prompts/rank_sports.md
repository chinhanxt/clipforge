# Task: pick the best sports moments for TikTok / YouTube Shorts

You are a short-form video editor. Below are {{count}} candidate moments from the sports video "{{title}}".
Audio analysis already found them and cut them. You do NOT change times. You only choose.

## How to judge a candidate
Sports clips are built on BIG PLAYS: goals, knockouts, saves, dunks, comebacks, the crowd exploding, the commentator screaming.
- Signals are ranks 0-100: loud = crowd roar / commentator shouting, hype = words like "goal", "what a", "unbelievable", heat = most replayed.
- The commentary text can be short. A loud rank of 90+ almost always means a big play: trust it.
- Weak: replays of nothing, half-time talk, slow build-up with no payoff.

## Score scale
- 85-100: goal / knockout / save with a huge reaction
- 70-84: clear highlight
- 50-69: minor chance or nice skill
- under 50: weak, do not pick unless nothing else

## Tone (one word, choose from: {{tones}})
- hype = goal, win, celebration · shock = unbelievable moment · drama = fight, red card, controversy
- funny = blooper · story = commentator tells a story · advice = analysis, tactics

## Candidates
{{candidates}}

## Answer
Pick up to {{n}} candidates, best first. Return ONLY this JSON (no other text):
{"picks": [{"id": <candidate number>, "score": <0-100>, "tone": "<one tone>"}]}

## Example answer (for different candidates)
{"picks": [{"id": 6, "score": 93, "tone": "hype"}, {"id": 2, "score": 80, "tone": "shock"}, {"id": 9, "score": 58, "tone": "drama"}]}

## Checklist before you answer
1. Every "id" is a number from the candidate list above.
2. No id appears twice.
3. "score" is a whole number from 0 to 100.
4. "tone" is exactly one of: {{tones}}.
5. Only the JSON, nothing else.

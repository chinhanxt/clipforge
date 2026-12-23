# Task: write the text for {{count}} short clips from "{{title}}"

For each clip below, write:
- "title": short clip title in {{lang}}, max 70 characters, no emoji. Used as the YouTube Shorts title.
- "hook": 3-7 words in {{lang}} shown on screen in the first 3 seconds. Makes people stay. No emoji, no hashtags.
- "caption": the post caption in {{lang}}: 1-2 sentences, then 2-5 hashtags at the end (like #podcast #motivation).
- "reason": WHY this clip can go viral, in Vietnamese WITH FULL DIACRITICS (có dấu), 1-2 concrete sentences.
- "topic": 2-5 word topic label in Vietnamese with full diacritics.

Rules:
- Write about what is REALLY said in the clip text. Do not invent facts or names.
- Match the tone given for each clip.
- If {{lang}} is Vietnamese, title / hook / caption must have full Vietnamese diacritics.

## Clips
{{clips}}

## Answer
Return ONLY this JSON, one entry per clip id above (no other text):
{"clips": [{"id": <clip id>, "title": "...", "hook": "...", "caption": "...", "reason": "...", "topic": "..."}]}

## Example (clip about a man who quit his job, language English)
{"clips": [{"id": 3, "title": "He Quit a $300k Job for This", "hook": "He walked away from $300k",
  "caption": "Would you leave a safe job to chase this? #career #motivation #podcast",
  "reason": "Câu chuyện bỏ việc lương cao tạo tò mò ngay câu đầu, kết thúc bằng bài học rõ ràng nên người xem dễ chia sẻ.",
  "topic": "Bỏ việc theo đam mê"}]}

## Checklist before you answer
1. There is exactly one entry for every clip id listed above.
2. hook has 3-7 words. caption ends with 2-5 hashtags.
3. reason and topic are Vietnamese with full diacritics.
4. Only the JSON, nothing else.

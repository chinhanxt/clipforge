# Task: translate subtitle lines into {{lang}}

Below are the on-screen subtitle lines of one or more video clips. Each clip has numbered lines, in order.
Translate EACH line into natural, casual spoken {{lang}}.

Rules:
- For every clip, give exactly as many lines as it has, in the same order. Line 1 -> line 1, line 2 -> line 2 ...
- Never merge two lines and never split one line, even if a sentence continues on the next line.
- Keep each line short (about the same length as the input). No quotes, no numbering in the output.
- If {{lang}} is Vietnamese, use full diacritics.

## Clips
{{clips}}

## Answer
Return ONLY this JSON, one key per clip, each a list of translated lines (no other text):
{{shape}}

## Example (one clip "0" with 3 lines -> Vietnamese)
Input:
Clip "0" (3 lines):
1. I can't believe
2. he just did that
3. bro what
Answer:
{"0": ["Không thể tin nổi", "anh ta vừa làm thế", "trời ơi cái gì vậy"]}

## Checklist before you answer
1. One key per clip, using the same keys as above.
2. Each list has exactly the number of lines that clip has.
3. Only the JSON, nothing else.

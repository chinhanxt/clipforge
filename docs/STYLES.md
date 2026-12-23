# Viết một phong cách

Một file: `styles/<id>/style.json` (của riêng bạn: `data/styles/<id>/`). Phong cách không vẽ gì, nó chọn mẫu và đặt màu, chữ, nhịp.

```json
{
  "id": "talk", "name": "Trò chuyện",
  "what": "Podcast: the sentence is the design. Soft captions, serif italics on key words.",
  "for": ["podcast", "interview"], "tones": ["advice", "story"],
  "tokens": {"display": "Bricolage", "dw": "750", "accent": "#FF7A4D", "accent-ink": "#1B0B05", "paper": "#FFFFFF", "paper-ink": "#191820", "radius": "22px", "enter": "rise"},
  "hook": {"block": "hook-talk", "secs": 3.2},
  "captions": {"block": "cap-soft", "words": 6},
  "frame": "frame-dark", "transition": null,
  "graphics": ["name", "quote", "stat", "list"],
  "look": {"ff": "eq=contrast=1.04:saturation=1.02:brightness=0.005", "css": "contrast(1.04) saturate(1.02) brightness(1.01)"},
  "sfx": {"hook": null, "cut": null, "gain": -18}
}
```

- `what` `for` `tones`: đạo diễn đọc để chọn phong cách hợp video.
- `tokens`: đè lên `TOKENS` trong `engine/base.js`. `display` phải là một font có trong `engine/fonts`.
- `graphics`: những đồ hoạ được phép dùng, theo thứ tự ưa thích.
- `look.ff` chỉnh màu trong bản xuất, `look.css` là cùng mức chỉnh ở dạng CSS.

Không muốn viết tay: **Kho mẫu → Học từ video**, hoặc `./clipforge.sh clone-style <link hoặc file>`. AI đo màu, cỡ chữ, vị trí, nhịp cắt rồi viết file này cho bạn.

Xem nhanh: `./clipforge.sh sheet anh.jpg <id>`

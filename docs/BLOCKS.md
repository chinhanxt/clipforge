# Viết một mẫu (block)

Một mẫu là một thư mục `blocks/<id>/` có hai file. Thả vào là có ngay trong Kho mẫu, Phòng dựng, chat và danh sách của đạo diễn. Mẫu riêng của bạn có thể để ở `data/blocks/<id>/`.

## block.json: nó là gì

```json
{"id": "price-tag", "kind": "graphic", "name": "Thẻ giá", "what": "A price tag swings in.", "when": "The speaker names a price.",
 "secs": [2, 4], "zone": "card", "sfx": "tick",
 "props": {"price": {"type": "text", "max": 10, "need": true, "number": true, "hint": "as said: $49"}, "icon": {"type": "icon"}},
 "demo": {"price": "$49", "icon": "tag"}}
```

| Khoá | |
|---|---|
| `kind` | `hook` `caption` `graphic` `frame` `transition` `end` `extra` `effect` |
| `what` `when` | Tiếng Anh, AI đọc hai dòng này để quyết định có dùng hay không |
| `secs` | Ngắn nhất, dài nhất trên màn hình |
| `zone` | Chỗ đứng: `hook` `card` `low` `caption` `full` `wide` `point`. Bố cục tính toạ độ sao cho không che mặt và phụ đề |
| `sfx` | `boing boom chime glitch hit paper pop rise scribble shimmer shutter soft stinger tick type whoosh` |
| `props` | `text` `rich` (cho `*nhấn*`) `number` `choice` (`of`) `color` `icon` `list` (`min max each`) `rows` (`min max of`). `need` là bắt buộc, `number` là số phải có trong lời nói |
| `demo` | Dữ liệu cho hình mẫu sống trong kho |

Riêng `effect`: `group` để xếp nhóm, `person: true` nếu cần tách người, `layers: ["back","front"]` nếu có phần đứng sau lưng người, `captions: false` nếu phải ẩn phụ đề, `scene` để đổi chính hình quay:

```json
"scene": {"tone": "$tone|moody", "keys": {"grade": [[0, 0], [0.5, 1], [-0.5, 1], [-0.0, 0]], "scale": [[0, 1], [0.4, 1.1], [-0.0, 1]]}}
```

Mốc giây dương tính từ đầu, âm tính từ cuối. `$tone` lấy từ props, sau `|` là mặc định.

## block.js: nó trông thế nào

```js
export default ({html, css, icon, count, ease, prog}) => ({
  css: css`.card{padding:calc(40px*var(--fit)) calc(60px*var(--fit))} .n{font-size:calc(200px*var(--fit));white-space:nowrap}`,
  html: p => html`<div class="ctr"><div class="card" data-fit=".45,1" data-box>${p.icon && icon(p.icon)}<div class="n dis num">${p.price}</div></div></div>`,
  ready: root => ({n: root.querySelector('.n')}),                       // tuỳ chọn, chạy một lần
  busy: () => [[0, 1.05]],                                              // lúc nào seek làm đổi hình
  seek(root, t, p, {mem}) { mem.n.textContent = count(p.price, ease.expo(prog(t, .1, .9))); },
});
```

Bốn luật:

1. **Cùng giây, cùng hình.** Chỉ dùng CSS animation và `seek(t)`. Không `Date`, `Math.random`, `setTimeout`, `transition`. Cần ngẫu nhiên thì `rand(seed)`.
2. **Màu và chữ lấy từ phong cách**: `var(--accent)`, `var(--paper)`, `var(--radius)`, class `.dis` cho chữ tiêu đề. Nhờ vậy một mẫu dùng được cho mọi phong cách. Danh sách đầy đủ ở `engine/base.js`.
3. **Chữ tự co**: đặt `data-fit="nhỏ nhất,lớn nhất"` ở khối ngoài và nhân kích thước với `var(--fit)`. `data-box` đánh dấu phần phải nằm trong khung, `data-nowrap` là chữ không được xuống dòng.
4. **Rời màn hình** bằng class `.card` hoặc `.bye` (0,28 giây cuối). `var(--d)` là độ dài của mẫu.

`html` tự chống chèn mã. Bộ đồ nghề còn có `words` `chars` `lines` `icon` `kit.logo` `kit.pic` `kit.window`, xem `engine/kit.js`.

## Kiểm

```bash
.venv/bin/python -m pytest tests -q -k price-tag     # hợp lệ, biên dịch được
```

rồi mở Kho mẫu và tải lại trang: mẫu chạy ngay với `demo`.

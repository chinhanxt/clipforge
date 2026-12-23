# Ngân hàng mẫu ClipForge

Mỗi mẫu là một file JSON. Tên file phải trùng `id`. AI chỉ gắn **tông cảm xúc** cho từng clip
(`hype`, `funny`, `shock`, `drama`, `story`, `advice`); code lấy mẫu có tông đó trong trường `tones`
(mẫu mặc định của loại video được ưu tiên nếu nó có tông đó, sau đó là mẫu ghi tông ấy sớm nhất trong danh sách).
Thêm/sửa file xong bấm **Tải lại mẫu** ở trang Ngân hàng mẫu (hoặc `POST /api/templates/reload`).

Trường chung (bắt buộc):

| Trường | Ý nghĩa |
|---|---|
| `id` | mã mẫu, trùng tên file |
| `name` | tên hiển thị |
| `modes` | loại video dùng được: `podcast`, `gaming`, `sports` |
| `description` | mẫu trông thế nào |
| `use_when` | khi nào nên dùng — hiển thị cho người chọn tay trên giao diện |
| `tones` | tông cảm xúc mà mẫu này hợp, thứ tự = mức ưu tiên. Giá trị: `hype` `funny` `shock` `drama` `story` `advice`. Để `[]` hoặc bỏ trống = mẫu chỉ dùng khi chọn tay, AI không bao giờ tự chọn |

## layouts/ — bố cục khung 9:16

| Trường | Ý nghĩa |
|---|---|
| `engine` | `face` (bám mặt, theo cảnh), `speaker_split` (2 người trên/dưới), `split` (webcam trên, game dưới), `fit` (giữ khung + nền), `fill` (cắt giữa) |
| `params` | `split`: `cam_ratio` 0.3–0.6 (phần trên cho webcam). `fit`: `crop` 0.5–1.0 (giữ bao nhiêu chiều ngang), `bg` `blur`/`black`/`white` |
| `fallback` | mẫu dùng khi không nhận ra webcam/2 người (vd `fit-blur`); `null` = không cần |

## captions/ — phụ đề (`style`)

| Trường | Ý nghĩa |
|---|---|
| `font` | tên font trong `assets/fonts` (Be Vietnam Pro Black/ExtraBold/Bold, Anton, Bangers, Paytone One, Itim) |
| `size`, `outline`, `shadow` | cỡ chữ (px trên khung 1080x1920), độ dày viền, bóng |
| `color`, `highlight`, `outline_color` | màu `#RRGGBB`; `highlight` = chữ đang đọc |
| `box` | `true` = chữ nằm trên hộp nền; màu hộp lấy từ `outline_color`, độ trong từ `outline_alpha` (0 = đặc) |
| `mode` | `karaoke` (tô chữ đang đọc), `phrase` (cả cụm), `word` (từng chữ một) |
| `words` | số chữ mỗi nhịp |
| `uppercase`, `pop` | in hoa; nảy chữ khi xuất hiện |

## hooks/ — chữ hook đầu clip (`style`)

| Trường | Ý nghĩa |
|---|---|
| `font`, `size`, `color`, `uppercase` | như phụ đề |
| `bg` | màu hộp nền; bỏ trống = không hộp, chữ viền đen dày `outline` |
| `position` | `top` hoặc `center` |
| `seconds` | hiện bao lâu |
| `anim` | `fade`, `pop`, `slam` |

Mặc định theo loại video nằm ở `DEFAULTS` trong `clipforge/templates.py`.

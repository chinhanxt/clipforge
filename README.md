# ClipForge

Biến video dài thành clip dọc đã dựng hoàn chỉnh. **Mẫu làm phần hình, AI chỉ chọn và điền chữ**, nên clip ra đều tay, xuất lại bao nhiêu lần cũng giống hệt.

- **116 mẫu, 12 phong cách**: tiêu đề, phụ đề, đồ hoạ, khung, chuyển cảnh, 55 hiệu ứng. Mỗi mẫu là một thư mục `block.json` + `block.js`.
- **Phòng dựng trên web**: xem trước 60 hình/giây đúng như bản xuất, cắt bằng cách bôi chữ, kéo thả, hoàn tác, lưu từng phiên bản.
- **Trò chuyện với Claude** đã đăng nhập sẵn trên máy: nhờ sửa clip bằng lời, Claude tự xem khung hình và kiểm lại. Việc đăng bài luôn hỏi trước.
- **Cắm rút AI**: mỗi việc (chọn đoạn, đạo diễn, viết chữ, dịch…) nối vào Claude, Codex, Gemini, Grok, Antigravity hoặc API kiểu OpenAI; hỏng thì tự chuyển cái kế.
- **Autopilot**: theo dõi kênh nguồn, tự cắt, tự dựng, tự kiểm, giữ lại / gửi Drive / xếp lịch đăng.
- **Học phong cách** từ một video bất kỳ thành phong cách mới dùng lại được.

## Cài

Cần Linux, Python 3.12, FFmpeg, Node 22+, Google Chrome và ít nhất một AI (mặc định là [Claude Code](https://claude.com/claude-code) đã đăng nhập). Có card NVIDIA thì nhanh hơn nhiều; không có vẫn chạy.

```bash
git clone https://github.com/chinhanxt/clipforge && cd clipforge
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
./clipforge.sh doctor      # máy còn thiếu gì
./run.sh                   # http://127.0.0.1:7860
```

## Dòng lệnh

```bash
./clipforge.sh make https://youtu.be/... --style volt     # tạo clip
./clipforge.sh clips                                      # xem clip
./clipforge.sh clone-style video-mau.mp4                  # học phong cách
./clipforge.sh sheet anh.jpg volt talk                    # ảnh xem nhanh phong cách
```

`./clipforge.sh <lệnh> --help` cho đủ tuỳ chọn.

## Cho AI khác điều khiển

Mọi việc web làm được đều có dưới dạng công cụ MCP:

```bash
claude mcp add clipforge -- /đường/dẫn/clipforge/clipforge.sh mcp
```

hoặc nối HTTP tới `http://127.0.0.1:7860/mcp`. Hướng dẫn cho AI: [skills/clipforge/SKILL.md](skills/clipforge/SKILL.md).

## Bên trong

```
video ─ tải + bóc lời ─ chọn đoạn hay ─ đạo diễn (AI chọn phong cách, điền mẫu)
                                              │
                                         edit.json   ← web, chat, MCP đều sửa ở đây
                                              │  compile.py: tất định
                                         comp.json
                                       ┌──────┴──────┐
                              player.js (xem trước)  export.py (MP4)
```

| Thư mục | |
|---|---|
| `blocks/` `styles/` | Mẫu và phong cách. Thêm thư mục là có mẫu mới: [BLOCKS](docs/BLOCKS.md), [STYLES](docs/STYLES.md) |
| `engine/` | Sân khấu HTML/CSS và máy phát WebGL dùng chung cho xem trước, kho mẫu và bản xuất |
| `clipforge/edit/` | Đạo diễn, biên dịch, tách người, xuất, kiểm lỗi |
| `clipforge/providers.py` | Bảng cắm AI: [PROVIDERS](docs/PROVIDERS.md) |
| `clipforge/prompts/` | Câu lệnh cho AI, sửa là chạy theo ngay |

Kiểm nhanh: `.venv/bin/python -m pytest tests -q` (vài giây, không cần mạng hay card đồ hoạ).

## Giấy phép

MIT. Ghi công trong [NOTICE](NOTICE). Chỉ dùng video bạn có quyền dùng.

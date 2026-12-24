<div align="center">

<img src="docs/images/logo.svg" width="84" alt="">

# ClipForge

**Đưa vào video dài. Nhận về clip dọc dựng xong.**

Mẫu làm phần hình, AI chỉ chọn và điền chữ,<br>nên clip nào cũng chỉn chu và xuất lại bao nhiêu lần cũng giống hệt.

[![tests](https://github.com/chinhanxt/clipforge/actions/workflows/tests.yml/badge.svg)](https://github.com/chinhanxt/clipforge/actions/workflows/tests.yml)
[![giấy phép](https://img.shields.io/badge/giấy_phép-MIT-1a73e8)](LICENSE)

[Cài đặt](#cài-đặt) · [Tính năng](#tính-năng) · [Dòng lệnh](#dòng-lệnh) · [Tài liệu](#tài-liệu) · [English](README.md)

<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/studio-dark.webp">
  <img src="docs/images/studio.webp" width="100%" alt="Phòng dựng ClipForge">
</picture>

</div>

## Tính năng

<table>
<tr>
<td width="50%" valign="top"><img src="docs/images/bank.webp" alt="Kho mẫu"><h3>116 mẫu, 12 phong cách</h3>Tiêu đề, phụ đề, đồ hoạ, khung, chuyển cảnh và 55 hiệu ứng, xem chạy ngay. Thả thêm một thư mục là có mẫu mới.</td>
<td width="50%" valign="top"><img src="docs/images/library.webp" alt="Thư viện"><h3>Clip có điểm và lý do</h3>Chấm theo độ to, phản ứng và chỗ người xem tua lại nhiều.</td>
</tr>
<tr>
<td valign="top"><img src="docs/images/chat.webp" alt="Trò chuyện"><h3>Cứ nói là làm</h3>Nhắn Claude bằng lời thường. Claude tìm clip, sửa, xem lại khung hình rồi xuất, từng bước đều hiện ra.</td>
<td valign="top"><img src="docs/images/queue.webp" alt="Hàng đợi"><h3>Hàng đợi tự chạy</h3>Xếp nhiều video dài cùng lúc, máy làm lần lượt và hiện tiến độ từng bước.</td>
</tr>
<tr>
<td valign="top"><img src="docs/images/ai.webp" alt="Cắm AI"><h3>Cắm AI nào cũng được</h3>Kéo dây từ việc sang AI: Claude, Codex, Gemini, Grok, Antigravity hoặc máy chủ kiểu OpenAI. Hết lượt thì AI kế làm tiếp.</td>
<td valign="top"><img src="docs/images/accounts.webp" alt="Tài khoản"><h3>Mỗi AI nhiều tài khoản</h3>Đăng nhập ngay trên web hoặc dán khoá API. Mỗi tài khoản một thư mục trên máy bạn, không vào git.</td>
</tr>
<tr>
<td valign="top"><img src="docs/images/autopilot.webp" alt="Autopilot"><h3>Autopilot</h3>Canh nguồn, cắt, dựng, tự kiểm, rồi giữ lại, gửi Drive hoặc xếp lịch. Tắt sẵn cho tới khi bạn bật.</td>
<td valign="top"><img src="docs/images/schedule.webp" alt="Lịch đăng"><h3>Lịch đăng</h3>Chọn clip, ngày và giãn cách, xem trước cả tuần. Không bài nào lên khi bạn chưa đồng ý.</td>
</tr>
</table>

**Còn có:** cắt bằng cách bôi chữ · mỗi thay đổi là một phiên bản quay lại được · học phong cách từ video bất kỳ · dịch phụ đề · lồng tiếng clip không lời · bỏ khoảng lặng · giao diện sáng và tối.

<div align="center"><img src="docs/images/templates.gif" width="100%" alt="Các mẫu đang chạy"></div>

## Cài đặt

Cần Linux, Python 3.12, FFmpeg, Node 22+, Google Chrome và một AI. Mặc định là [Claude Code](https://claude.com/claude-code) đã đăng nhập, AI khác thêm ở trang Tài khoản. Có card NVIDIA thì nhanh hơn nhiều, không có vẫn chạy.

```bash
git clone https://github.com/chinhanxt/clipforge && cd clipforge
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
./clipforge.sh doctor      # máy còn thiếu gì
./run.sh                   # http://127.0.0.1:7860
```

<img src="docs/images/create.webp" width="100%" alt="Trang Tạo clip">

Dán link hoặc thả file, chọn phong cách hoặc để AI chọn, rồi bấm **Tạo clip**.

## Dòng lệnh

```bash
./clipforge.sh make https://youtu.be/... --style volt     # tạo clip
./clipforge.sh clips                                      # xem clip
./clipforge.sh clone-style video-mau.mp4                  # học phong cách
```

Cho AI khác điều khiển qua MCP: `claude mcp add clipforge -- /đường/dẫn/clipforge/clipforge.sh mcp`

## Tài liệu

[Viết một mẫu](docs/BLOCKS.md) · [Viết một phong cách](docs/STYLES.md) · [AI và tài khoản](docs/PROVIDERS.md) · [Cách hoạt động](README.md#how-it-works) · [Đóng góp](CONTRIBUTING.md)

## Giấy phép

[MIT](LICENSE), ghi công trong [NOTICE](NOTICE). Chỉ dùng video bạn có quyền dùng.

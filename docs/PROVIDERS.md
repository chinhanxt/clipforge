# Cắm rút AI

Mỗi việc nối với một AI ở trang **Cắm AI**. Một AI hỏng (hết hạn mức, mất đăng nhập) thì việc tự sang AI kế trong danh sách dự phòng.

| Việc | Làm gì |
|---|---|
| `rank` | Đọc lời thoại, chọn đoạn hay |
| `copy` | Tiêu đề, câu mở đầu, caption |
| `direct` | Chọn phong cách, đồ hoạ, hiệu ứng, chỗ cắt |
| `translate` | Dịch phụ đề |
| `voiceover` | Viết lời đọc cho clip không có lời |
| `chat` | Trợ lý trong Phòng dựng, chỉ chạy bằng Claude |

## Nhiều tài khoản

Trang **Tài khoản** giữ bao nhiêu tài khoản cho mỗi AI cũng được. Bấm vào tài khoản muốn dùng, bấm **Kiểm tra** để xem còn chạy không.

| AI | Thêm tài khoản |
|---|---|
| Claude, Gemini | Đăng nhập trên trang của hãng rồi dán mã, hoặc khoá API |
| Codex, Grok | Nhập mã hiện trên màn hình vào trang của hãng, hoặc khoá API |
| Antigravity | Đăng nhập Google rồi dán địa chỉ trang cuối. Mọi tài khoản dùng chung |
| Máy chủ riêng | Địa chỉ, model, khoá. Dùng được với Ollama, LM Studio, OpenRouter… |

ClipForge gọi chính lệnh đăng nhập của từng hãng, mỗi tài khoản một thư mục trong `data/secrets/ai/`, không vào git, không đụng tài khoản đang dùng trên máy và không thấy mật khẩu.

AI yếu vẫn làm được vì mọi câu trả lời đều qua kiểm: đúng dạng, đủ ngắn, số phải có trong lời nói. Sai thì trả lại kèm lỗi một lần, vẫn sai thì dùng bản dựng mặc định.

## Thêm một AI

Trong `clipforge/providers.py`, viết một hàm nhận câu lệnh và trả về chữ, rồi thêm một dòng vào `PROVIDERS`:

```python
def _mine(prompt, model, c, timeout):
    return cli(["my-ai", "--model", model or "default"], stdin=prompt, timeout=timeout, name="My AI")
```

## Cài đặt riêng của máy

Mọi biến `CLIPFORGE_...` trong `clipforge/config.py` đặt được ở `data/env`, mỗi dòng một biến. File này không vào git.

```
CLIPFORGE_CLAUDE_MODEL=sonnet
CLIPFORGE_MUSE_CHANNELS=@kenh_cua_ban
CLIPFORGE_MUSE_THREAD=<mã thread Muse>
```

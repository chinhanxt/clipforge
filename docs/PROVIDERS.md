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

| AI | Cần gì |
|---|---|
| Claude, Codex, Gemini, Grok | Lệnh của hãng đã cài và đã đăng nhập trên máy. ClipForge không giữ mật khẩu |
| agy | Tài khoản thêm ở trang Tài khoản |
| API kiểu OpenAI | Địa chỉ, tên mô hình, khoá. Dùng được với Ollama, LM Studio, OpenRouter… Khoá nằm ở `data/secrets/`, không vào git |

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

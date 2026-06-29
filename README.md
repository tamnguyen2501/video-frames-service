# video-frames-service

Microservice nhỏ cho pipeline UA Tools: nhận **link YouTube** → tải video (`yt-dlp`) → cắt frame định kỳ (`ffmpeg`) → trả về **danh sách ảnh base64** để đẩy vào **Claude vision** (phân tích UI/UX/core loop của game đối thủ).

Dùng bởi: **Competitor Compare — Profiler** (và có thể Creative Analysis).

---

## API

### `GET /health`
Trả `{ "status": "ok" }`.

### `POST /frames`
Header: `x-api-key: <SERVICE_KEY>`

Body:
```json
{ "url": "https://youtu.be/xxxx", "every_sec": 3, "max_frames": 40 }
```

Response:
```json
{ "count": 12, "frames_b64": ["<base64>", "..."] }
```

| Field | Mặc định | Ý nghĩa |
|---|---|---|
| `url` | (bắt buộc) | Link video |
| `every_sec` | 3 | Cắt 1 frame mỗi N giây (1–30) |
| `max_frames` | 40 | Trần số frame — **chặn chi phí Claude vision** (1–120) |

---

## Biến môi trường

| Biến | Bắt buộc | Ghi chú |
|---|---|---|
| `SERVICE_KEY` | ✅ | Chuỗi bí mật; n8n gửi qua header `x-api-key` |
| `PORT` | (Railway tự set) | Local default 8000 |

---

## Chạy local (Docker)

```bash
docker build -t video-frames .
docker run -p 8000:8000 -e SERVICE_KEY=change-me video-frames
```

Test (PowerShell):
```powershell
.\test.ps1 -BaseUrl "http://localhost:8000" -ServiceKey "change-me"
```
→ in ra số frame + lưu `frame_0.jpg` để xem bằng mắt.

---

## Deploy lên Railway

1. Push repo này lên GitHub.
2. Railway → **+ New → GitHub Repo** → chọn repo. Railway tự nhận `Dockerfile` (qua `railway.json`).
3. **Variables**: `SERVICE_KEY=<chuỗi-random-dài>`.
4. **Settings → Networking → Generate Domain**, để target port theo `$PORT`.
5. Test: `.\test.ps1 -BaseUrl "https://<domain>" -ServiceKey "<key>"`.

---

## Gọi từ n8n (node HTTP Request)

- Method: `POST`
- URL: `https://<domain>/frames`
- Headers: `x-api-key = <SERVICE_KEY>`
- Body (JSON): `{ "url": "{{ $json.youtube_url }}", "every_sec": 3 }`
- Output `frames_b64` → map từng phần tử thành image block cho node Claude vision.

---

## Lưu ý
- `max_frames` là van kiểm soát chi phí: video càng dài, đặt thấp để tránh đốt token vision.
- Service xử lý **đồng bộ** (tải + cắt rồi mới trả). Video dài có thể chạm timeout 300s — chia nhỏ hoặc giảm chất lượng tải nếu cần.
- Chỉ dùng cho mục đích phân tích cạnh tranh hợp pháp; tôn trọng ToS của nguồn video.

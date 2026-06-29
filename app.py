"""
video-frames-service
--------------------
Microservice: nhận link YouTube (hoặc URL video bất kỳ yt-dlp hỗ trợ),
tải video, cắt frame định kỳ bằng ffmpeg, trả về danh sách ảnh base64
để đẩy thẳng vào Claude vision.

Endpoints:
  GET  /health           -> kiểm tra sống
  POST /frames           -> { url, every_sec, max_frames } -> { count, frames_b64 }
"""

import base64
import glob
import logging
import os
import subprocess
import tempfile

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("video-frames")

API_KEY = os.environ.get("SERVICE_KEY", "change-me")

app = FastAPI(title="video-frames-service", version="1.0.0")


class FramesRequest(BaseModel):
    url: str = Field(..., description="Link YouTube / video URL")
    every_sec: int = Field(3, ge=1, le=30, description="Cắt 1 frame mỗi N giây")
    max_frames: int = Field(40, ge=1, le=120, description="Trần số frame (chặn chi phí vision)")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/frames")
def frames(req: FramesRequest, x_api_key: str = Header(default="")):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="invalid api key")

    with tempfile.TemporaryDirectory() as d:
        video_path = os.path.join(d, "video.mp4")

        # 1) Tải video
        try:
            subprocess.run(
                ["yt-dlp", "-f", "mp4/bestvideo", "--no-playlist", "-o", video_path, req.url],
                check=True,
                capture_output=True,
                text=True,
                timeout=300,
            )
        except subprocess.CalledProcessError as e:
            log.error("yt-dlp failed: %s", e.stderr)
            raise HTTPException(status_code=422, detail=f"yt-dlp failed: {e.stderr[-500:]}")
        except subprocess.TimeoutExpired:
            raise HTTPException(status_code=504, detail="yt-dlp timeout (video quá dài?)")

        if not os.path.exists(video_path):
            raise HTTPException(status_code=422, detail="không tải được video")

        # 2) Cắt frame
        try:
            subprocess.run(
                ["ffmpeg", "-i", video_path, "-vf", f"fps=1/{req.every_sec}",
                 "-q:v", "3", os.path.join(d, "f_%03d.jpg")],
                check=True,
                capture_output=True,
                text=True,
                timeout=300,
            )
        except subprocess.CalledProcessError as e:
            log.error("ffmpeg failed: %s", e.stderr)
            raise HTTPException(status_code=500, detail=f"ffmpeg failed: {e.stderr[-500:]}")

        # 3) Đọc & encode base64 (giới hạn max_frames)
        files = sorted(glob.glob(os.path.join(d, "f_*.jpg")))[: req.max_frames]
        frames_b64 = [
            base64.b64encode(open(f, "rb").read()).decode("utf-8") for f in files
        ]

        log.info("extracted %d frames from %s", len(frames_b64), req.url)
        return {"count": len(frames_b64), "frames_b64": frames_b64}

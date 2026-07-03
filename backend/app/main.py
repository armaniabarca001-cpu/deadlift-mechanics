import base64
import os
import tempfile

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.claude_analysis import analyze_frames
from app.pose import MAX_FILE_SIZE_BYTES, VideoTooLongError, process_video

app = FastAPI()


class AnalyzeResponse(BaseModel):
    video_base64: str
    analysis: str


@app.post("/api/analyze", response_model=AnalyzeResponse)
async def analyze(video: UploadFile = File(...)):
    contents = await video.read()
    if len(contents) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(status_code=400, detail="Video is too large (max 50MB).")

    suffix = os.path.splitext(video.filename or "")[1] or ".mp4"
    input_fd, input_path = tempfile.mkstemp(suffix=suffix)
    with os.fdopen(input_fd, "wb") as f:
        f.write(contents)

    output_path = None
    try:
        output_path, sampled_frames = process_video(input_path)
        analysis_text = analyze_frames(sampled_frames)

        with open(output_path, "rb") as f:
            video_b64 = base64.standard_b64encode(f.read()).decode("utf-8")

        return AnalyzeResponse(video_base64=video_b64, analysis=analysis_text)
    except VideoTooLongError as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        os.remove(input_path)
        if output_path and os.path.exists(output_path):
            os.remove(output_path)


_frontend_dist = os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dist")
if os.path.isdir(_frontend_dist):
    app.mount("/", StaticFiles(directory=_frontend_dist, html=True), name="frontend")

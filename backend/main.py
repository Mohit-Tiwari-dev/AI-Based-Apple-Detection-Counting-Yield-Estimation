
from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from src.tracking import track_fruits
import shutil
import uuid
import cv2
from fastapi.middleware.cors import CORSMiddleware

from ultralytics import YOLO


app = FastAPI(
    title="AI Fruit Counting and Yield Estimation",
    description="API for fruit detection, counting and yield estimation",
    version="1.0.0"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:3000",
        "http://localhost:3000",
        "http://127.0.0.1:3002",
        "http://localhost:3002",
        "http://127.0.0.1:5500",
        "http://localhost:5500",
        "http://127.0.0.1:8000",
        "http://localhost:8000"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = ROOT / "models" / "best.pt"

UPLOAD_DIR = ROOT / "runs" / "uploads"
IMAGE_OUTPUT_DIR = ROOT / "runs" / "processed_images"
VIDEO_OUTPUT_DIR = ROOT / "runs" / "processed"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
IMAGE_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
VIDEO_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# Load YOLO model once when the API starts
model = YOLO(str(MODEL_PATH))


# --------------------------------------------------
# HOME ENDPOINT
# --------------------------------------------------

@app.get("/")
def home():
    return {
        "message": "AI Fruit Counting and Yield Estimation API is running!",
        "status": "success"
    }


# --------------------------------------------------
# IMAGE DETECTION ENDPOINT
# --------------------------------------------------

@app.post("/predict/image")
async def predict_image(file: UploadFile = File(...)):

    allowed_extensions = {".jpg", ".jpeg", ".png"}
    extension = Path(file.filename or "").suffix.lower()

    if extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail="Only JPG, JPEG and PNG images are allowed"
        )

    temp_path = UPLOAD_DIR / f"{uuid.uuid4().hex}{extension}"

    try:
        # Save uploaded image temporarily
        with temp_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Read image
        image = cv2.imread(str(temp_path))

        if image is None:
            raise HTTPException(
                status_code=400,
                detail="Invalid image file"
            )

        # Run YOLO detection
        results = model.predict(
            source=image,
            conf=0.25,
            verbose=False
        )

        result = results[0]

        # Extract detection details
        detections = []

        if result.boxes is not None:
            for box in result.boxes:
                detections.append({
                    "class_name": result.names[int(box.cls.item())],
                    "confidence": round(float(box.conf.item()), 3),
                    "bbox": [
                        round(float(value), 2)
                        for value in box.xyxy[0].tolist()
                    ]
                })

        total_apples = len(detections)

        # Generate annotated image
        annotated_image = result.plot()

        # Save annotated image
        output_filename = f"{uuid.uuid4().hex}.jpg"
        output_path = IMAGE_OUTPUT_DIR / output_filename

        saved = cv2.imwrite(str(output_path), annotated_image)

        if not saved:
            raise HTTPException(
                status_code=500,
                detail="Could not save processed image"
            )

        # Return detection results and download URL
        return {
            "filename": file.filename,
            "total_apples_detected": total_apples,
            "detections": detections,
            "processed_image_url": f"/images/{output_filename}"
        }

    finally:
        if temp_path.exists():
            temp_path.unlink()

        await file.close()


# --------------------------------------------------
# IMAGE DOWNLOAD ENDPOINT
# --------------------------------------------------

@app.get("/images/{filename}")
def download_image(filename: str):

    if (
        not filename
        or filename in {".", ".."}
        or "/" in filename
        or "\\" in filename
        or Path(filename).name != filename
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid image filename"
        )

    processed_dir = IMAGE_OUTPUT_DIR.resolve()
    image_path = (processed_dir / filename).resolve()

    if image_path.parent != processed_dir:
        raise HTTPException(
            status_code=400,
            detail="Invalid image filename"
        )

    if image_path.suffix.lower() != ".jpg":
        raise HTTPException(
            status_code=400,
            detail="Only JPG images can be downloaded"
        )

    if not image_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Processed image not found"
        )

    return FileResponse(
        path=image_path,
        media_type="image/jpeg",
        filename=image_path.name
    )


# --------------------------------------------------
# VIDEO TRACKING ENDPOINT
# --------------------------------------------------

@app.post("/predict/video")
def predict_video(
    file: UploadFile = File(...),
    average_weight: float = Form(150)
):

    if average_weight <= 0:
        raise HTTPException(
            status_code=400,
            detail="Average weight must be greater than 0"
        )

    allowed_extensions = {".mp4", ".avi", ".mov", ".mkv"}
    extension = Path(file.filename or "").suffix.lower()

    if extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail="Unsupported video format"
        )

    video_path = UPLOAD_DIR / f"{uuid.uuid4().hex}{extension}"
    output_path = VIDEO_OUTPUT_DIR / f"{video_path.stem}_tracked.mp4"

    try:
        # Save uploaded video temporarily
        with video_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Process video using YOLO and BoT-SORT
        results = track_fruits(
            video_path=video_path,
            output_path=output_path,
            average_weight=average_weight
        )

        # Add download URL to response
        results["processed_video_url"] = f"/videos/{output_path.name}"

        return results

    finally:
        if video_path.exists():
            video_path.unlink()

        file.file.close()


# --------------------------------------------------
# VIDEO DOWNLOAD ENDPOINT
# --------------------------------------------------

@app.get("/videos/{filename}")
def download_video(filename: str):

    if (
        not filename
        or filename in {".", ".."}
        or "/" in filename
        or "\\" in filename
        or Path(filename).name != filename
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid video filename"
        )

    processed_dir = VIDEO_OUTPUT_DIR.resolve()
    video_path = (processed_dir / filename).resolve()

    if video_path.parent != processed_dir:
        raise HTTPException(
            status_code=400,
            detail="Invalid video filename"
        )

    if video_path.suffix.lower() != ".mp4":
        raise HTTPException(
            status_code=400,
            detail="Only processed MP4 videos can be downloaded"
        )

    if not video_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Processed video not found"
        )

    return FileResponse(
        path=video_path,
        media_type="video/mp4",
        filename=video_path.name
    )


# --------------------------------------------------
# FRONTEND (open http://127.0.0.1:8000/app)
# --------------------------------------------------

FRONTEND_DIR = ROOT / "frontend"

if FRONTEND_DIR.exists():
    app.mount(
        "/app",
        StaticFiles(directory=str(FRONTEND_DIR), html=True),
        name="frontend"
    )


from pathlib import Path
from ultralytics import YOLO

# Find the project root directory
ROOT = Path(__file__).resolve().parent.parent

# Load the trained model once
model = YOLO(ROOT / "models" / "best.pt")


def detect_fruits(image, confidence=0.25):
    """
    Detect fruits in an image or video frame.
    Returns detection information.
    """

    results = model.predict(
        source=image,
        conf=confidence,
        verbose=False
    )

    result = results[0]
    detections = []

    for box in result.boxes:
        x1, y1, x2, y2 = box.xyxy[0].tolist()

        detections.append({
            "bbox": [x1, y1, x2, y2],
            "confidence": float(box.conf[0]),
            "class_id": int(box.cls[0]),
            "class_name": model.names[int(box.cls[0])]
        })

    return detections


# Test the detection function
if __name__ == "__main__":

    image_path = ROOT / "data" / "images" / "test" / "DSC_1042_17kv1r16k_9.jpg"

    detections = detect_fruits(image_path)

    print("Total apples detected:", len(detections))

    for detection in detections:
        print(detection)


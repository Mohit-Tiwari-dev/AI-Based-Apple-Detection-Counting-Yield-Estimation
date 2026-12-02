# 🍎 AI-Based Apple Detection, Counting and Yield Estimation

An AI-powered computer vision application that detects apples in images and videos, tracks them across video frames, counts stable tracks and estimates approximate fruit yield using YOLO and BoT-SORT.

## 📌 Project Overview

Manual fruit counting in orchards can be time-consuming. This project aims to simplify the process using Artificial Intelligence and Computer Vision.

Users can upload an apple image or video through a web interface. The system detects apples using a custom-trained YOLO model, tracks detected apples using BoT-SORT and calculates an approximate yield based on the final count.

**Current scope:** Apple detection and counting.

## 📸 Project Demo

### Apple Detection
![Apple Detection](demo/images/apple_detection_1.jpg)

### Apple Tracking
![Apple Tracking](demo/images/apple_detection_2.jpg)

### Video Demonstration
Watch the system detecting and tracking apples in orchard videos:

- [▶ Apple Tracking Demo 1](demo/videos/apple_tracking_1.mp4)
- [▶ Apple Tracking Demo 2](demo/videos/apple_tracking_2.mp4)

## 🎯 Objectives

- Detect apples in images and videos.
- Track detected apples across consecutive video frames.
- Assign tracking IDs to detected objects.
- Filter short-lived tracks before counting.
- Estimate approximate fruit yield.
- Provide a simple web interface for users.

## ✨ Key Features

- Custom-trained YOLO object detection.
- Apple detection with bounding boxes.
- Multi-object tracking using BoT-SORT.
- Stable-track filtering.
- Automated apple counting.
- Approximate yield estimation.
- Image and video processing.
- Web interface using FastAPI.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| YOLO (Ultralytics) | Apple detection |
| PyTorch | Deep learning framework |
| OpenCV | Image and video processing |
| BoT-SORT | Multi-object tracking |
| FastAPI | Backend development |
| HTML | Frontend structure |
| CSS | Frontend styling |
| JavaScript | Frontend functionality |

## ⚙️ How It Works

1. **Input:** User uploads an apple image or video.
2. **Detection:** Custom-trained YOLO model detects apples and generates bounding boxes.
3. **Tracking:** BoT-SORT associates detections across video frames and assigns tracking IDs.
4. **Filtering:** Tracks observed for at least 15 frames qualify for counting.
5. **Counting:** The system counts qualifying tracking IDs.
6. **Yield Estimation:** Approximate yield is calculated using the average apple weight.
7. **Output:** Processed media and results are displayed through the web interface.

## 📊 Sample Testing Results

One sample video processing run produced:

| Parameter | Result |
|---|---:|
| Video frames processed | 172 |
| Tracker IDs created | 45 |
| Stable tracks counted | 37 |
| Assumed average apple weight | 150 g |
| Estimated yield | 5.55 kg |

**Yield formula:**

Estimated Yield (kg) = Count × Average Weight (g) / 1000

Sample calculation:

37 × 150 / 1000 = **5.55 kg**

Note: The average weight of 150 g is an assumption for demonstration. These sample results are not a verified orchard-wide count or model accuracy measurement.

## 📁 Project Structure

```text
AI-Fruit-Yield-Estimation/
│
├── backend/
│   └── main.py
│
├── configs/
│   └── custom_botsort.yaml
│
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── script.js
│
├── models/
│   └── best.pt
│
├── results/
│   └── validation/
│
├── demo/
│   ├── images/
│   └── videos/
│
├── src/
│   ├── detection.py
│   ├── tracking.py
│   ├── counting.py
│   └── yield_estimation.py
│
├── requirements.txt
├── .gitignore
└── README.md
```

## 💻 Installation and Setup

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

### 2. Navigate to the project directory

```bash
cd AI-Fruit-Yield-Estimation
```

### 3. Create a virtual environment

```bash
python -m venv venv
```

### 4. Activate the environment

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Run the application

```bash
python -m uvicorn backend.main:app --reload
```

### 7. Open the application

Web application:

http://127.0.0.1:8000/app/

API documentation:

http://127.0.0.1:8000/docs

## ⚠️ Limitations

- Detection performance can be affected by lighting, blur and occlusion.
- Camera movement can affect tracking stability.
- A physical apple may receive a new tracking ID after prolonged occlusion or re-entry.
- The minimum-frame filtering threshold may exclude genuine short-lived tracks.
- Yield estimation depends on the assumed average apple weight.
- The current implementation supports apples only.

## 🚀 Future Improvements

- Improve tracking stability and counting reliability.
- Evaluate results against manually labelled orchard videos.
- Support additional fruit categories.
- Improve handling of occlusion and camera movement.
- Explore deployment for remote access.
---

⭐ If you find this project interesting, feel free to explore the repository!

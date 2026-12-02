const API_URL = "http://127.0.0.1:8000";
const STORAGE_KEY = "fruitvision-data";

// Elements
const imageInput = document.getElementById("imageInput");
const videoInput = document.getElementById("videoInput");
const imagePreview = document.getElementById("imagePreview");
const videoPreview = document.getElementById("videoPreview");

let selectedImage = null;
let selectedVideo = null;

let statistics = { fruits: 0, yield: 0, images: 0, videos: 0 };
let history = [];

// ---------- Saved data (survives page refresh) ----------

function loadSaved() {
    try {
        const saved = JSON.parse(localStorage.getItem(STORAGE_KEY));
        if (saved) {
            statistics = saved.statistics || statistics;
            history = saved.history || history;
        }
    } catch (error) {
        console.warn("Could not load saved data", error);
    }
}

function saveData() {
    try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify({ statistics, history }));
    } catch (error) {
        console.warn("Could not save data", error);
    }
}

// ---------- Helpers ----------

function showToast(message) {
    const toast = document.getElementById("toast");
    toast.textContent = message;
    toast.classList.add("show");
    setTimeout(() => toast.classList.remove("show"), 3500);
}

// Average apple weight comes from the Yield Estimation input,
// so image, video and calculator all use the same value.
function getAverageWeight() {
    const value = Number(document.getElementById("averageWeight").value);
    return Number.isFinite(value) && value > 0 ? value : 150;
}

async function readError(response) {
    try {
        const body = await response.json();
        return body.detail || JSON.stringify(body);
    } catch {
        return `Server error ${response.status}`;
    }
}

// Cross-origin <a download> is ignored by browsers, so fetch the file
// and download it from a local blob URL instead.
async function downloadFile(url, filename) {
    try {
        const response = await fetch(url);
        if (!response.ok) throw new Error("Download failed");
        const blob = await response.blob();
        const blobUrl = URL.createObjectURL(blob);

        const link = document.createElement("a");
        link.href = blobUrl;
        link.download = filename;
        document.body.appendChild(link);
        link.click();
        link.remove();

        setTimeout(() => URL.revokeObjectURL(blobUrl), 1000);
    } catch (error) {
        console.error(error);
        showToast("Could not download the file.");
    }
}

// ---------- Dashboard & history ----------

function updateDashboard() {
    document.getElementById("totalFruits").textContent = statistics.fruits;
    document.getElementById("totalYield").textContent = statistics.yield.toFixed(2) + " kg";
    document.getElementById("totalImages").textContent = statistics.images;
    document.getElementById("totalVideos").textContent = statistics.videos;
}

function addHistory(type, filename, count, yieldKg) {
    history.unshift({
        type,
        filename,
        count,
        yieldKg,
        date: new Date().toLocaleString()
    });

    history = history.slice(0, 50);
    renderHistory();
    saveData();
}

function renderHistory() {
    const historyList = document.getElementById("historyList");
    const emptyMessage = document.getElementById("historyEmpty");

    historyList.innerHTML = "";
    emptyMessage.hidden = history.length > 0;

    history.forEach(item => {
        const row = document.createElement("div");
        row.style.padding = "15px";
        row.style.borderBottom = "1px solid #e5ebe6";

        const title = document.createElement("strong");
        title.textContent = `${item.type}: ${item.filename}`;

        const details = document.createElement("p");
        details.textContent =
            `${item.count} apples | ${item.yieldKg.toFixed(2)} kg | ${item.date}`;
        details.style.fontSize = "12px";
        details.style.color = "#77847b";
        details.style.marginTop = "7px";

        row.append(title, details);
        historyList.appendChild(row);
    });
}

// Put the latest count into the yield calculator
function sendToCalculator(count) {
    document.getElementById("yieldCount").value = count;
}

// ---------- Image upload ----------

document.getElementById("browseImageBtn").addEventListener("click", () => imageInput.click());

imageInput.addEventListener("change", () => {
    const file = imageInput.files[0];
    if (!file) return;

    selectedImage = file;

    if (imagePreview.src.startsWith("blob:")) URL.revokeObjectURL(imagePreview.src);
    imagePreview.src = URL.createObjectURL(file);

    document.getElementById("imageFileName").textContent = file.name;
    document.getElementById("imagePreviewContainer").hidden = false;
    document.getElementById("imageResults").hidden = true;
});

document.getElementById("detectImageBtn").addEventListener("click", async () => {
    if (!selectedImage) {
        showToast("Please select an image first.");
        return;
    }

    const button = document.getElementById("detectImageBtn");
    button.disabled = true;
    button.textContent = "Detecting apples...";

    const formData = new FormData();
    formData.append("file", selectedImage);

    try {
        const response = await fetch(`${API_URL}/predict/image`, {
            method: "POST",
            body: formData
        });

        if (!response.ok) throw new Error(await readError(response));

        const data = await response.json();
        const imageURL = API_URL + data.processed_image_url;

        document.getElementById("imageCount").textContent = data.total_apples_detected;
        document.getElementById("annotatedImage").src = imageURL + "?t=" + Date.now();

        const downloadButton = document.getElementById("downloadImageBtn");
        downloadButton.removeAttribute("download");
        downloadButton.href = "#";
        downloadButton.onclick = event => {
            event.preventDefault();
            downloadFile(imageURL, "fruit_detection_result.jpg");
        };

        document.getElementById("imageResults").hidden = false;

        const estimatedYield = (data.total_apples_detected * getAverageWeight()) / 1000;

        statistics.fruits += data.total_apples_detected;
        statistics.images += 1;
        statistics.yield += estimatedYield;

        updateDashboard();
        addHistory("Image", data.filename, data.total_apples_detected, estimatedYield);
        sendToCalculator(data.total_apples_detected);
        saveData();

        showToast("Image detection completed.");

    } catch (error) {
        console.error(error);
        showToast(`Image detection failed: ${error.message}`);
    } finally {
        button.disabled = false;
        button.textContent = "Detect Apples";
    }
});

// ---------- Video upload ----------

document.getElementById("browseVideoBtn").addEventListener("click", () => videoInput.click());

videoInput.addEventListener("change", () => {
    const file = videoInput.files[0];
    if (!file) return;

    selectedVideo = file;

    if (videoPreview.src.startsWith("blob:")) URL.revokeObjectURL(videoPreview.src);
    videoPreview.src = URL.createObjectURL(file);

    document.getElementById("videoFileName").textContent = file.name;
    document.getElementById("videoPreviewContainer").hidden = false;
    document.getElementById("videoResults").hidden = true;
});

document.getElementById("analyzeVideoBtn").addEventListener("click", async () => {
    if (!selectedVideo) {
        showToast("Please select a video first.");
        return;
    }

    const button = document.getElementById("analyzeVideoBtn");
    button.disabled = true;
    button.textContent = "Tracking video... this can take a few minutes";

    const formData = new FormData();
    formData.append("file", selectedVideo);
    formData.append("average_weight", getAverageWeight());

    try {
        const response = await fetch(`${API_URL}/predict/video`, {
            method: "POST",
            body: formData
        });

        if (!response.ok) throw new Error(await readError(response));

        const data = await response.json();
        const videoURL = API_URL + data.processed_video_url;

        document.getElementById("videoCount").textContent = data.total_apples_counted;

        let notice = "";
        if (data.browser_playable === false) {
            notice = `<p style="color:#b45309"><strong>Note:</strong> the video could not be converted for browser playback.
                Install ffmpeg (<code>pip install imageio-ffmpeg</code>) and process again, or use the download button.</p>`;
        }

        document.getElementById("videoSummary").innerHTML = `
            ${notice}
            <p><strong>Frames processed:</strong> ${data.frames_processed}</p>
            <p><strong>Tracker IDs created:</strong> ${data.unique_tracked_ids}</p>
            <p><strong>Apples counted (stable tracks):</strong> ${data.total_apples_counted}</p>
            <p><strong>Average apple weight:</strong> ${data.average_apple_weight_grams} g</p>
            <p><strong>Estimated yield:</strong> ${data.estimated_yield_kg} kg</p>
        `;

        let processedVideo = document.getElementById("processedVideo");

        if (!processedVideo) {
            processedVideo = document.createElement("video");
            processedVideo.id = "processedVideo";
            processedVideo.controls = true;
            processedVideo.style.width = "100%";
            processedVideo.style.maxHeight = "450px";
            processedVideo.style.borderRadius = "10px";
            processedVideo.style.marginBottom = "20px";
            document.getElementById("videoSummary").before(processedVideo);
        }

        processedVideo.src = videoURL + "?t=" + Date.now();
        processedVideo.load();

        const downloadButton = document.getElementById("downloadVideoBtn");
        downloadButton.removeAttribute("download");
        downloadButton.href = "#";
        downloadButton.onclick = event => {
            event.preventDefault();
            downloadFile(videoURL, "fruit_tracking_result.mp4");
        };

        document.getElementById("videoResults").hidden = false;

        statistics.fruits += data.total_apples_counted;
        statistics.videos += 1;
        statistics.yield += data.estimated_yield_kg;

        updateDashboard();
        addHistory("Video", data.video_name, data.total_apples_counted, data.estimated_yield_kg);
        sendToCalculator(data.total_apples_counted);
        saveData();

        showToast("Video tracking completed.");

    } catch (error) {
        console.error(error);
        showToast(`Video processing failed: ${error.message}`);
    } finally {
        button.disabled = false;
        button.textContent = "Start Tracking";
    }
});

// ---------- Manual yield calculator ----------

document.getElementById("calculateYieldBtn").addEventListener("click", () => {
    const count = Number(document.getElementById("yieldCount").value);
    const weight = Number(document.getElementById("averageWeight").value);

    if (!Number.isInteger(count) || count < 0 || !Number.isFinite(weight) || weight <= 0) {
        showToast("Enter a whole apple count and a weight above 0.");
        return;
    }

    const totalYield = (count * weight) / 1000;

    document.getElementById("yieldValue").textContent = totalYield.toFixed(2) + " kg";
    document.getElementById("yieldResult").hidden = false;
});

// ---------- Navigation: highlight section while scrolling ----------

const sectionTitles = {
    "dashboard": "Dashboard",
    "image-analysis": "Image Analysis",
    "video-analysis": "Video Analysis",
    "yield": "Yield Estimation",
    "history": "Analysis History"
};

function setActiveSection(id) {
    document.querySelectorAll(".nav-link").forEach(link => {
        link.classList.toggle("active", link.getAttribute("href") === `#${id}`);
    });

    const title = sectionTitles[id] || "Dashboard";
    document.querySelector(".topbar h1").textContent = title;
    document.querySelector(".breadcrumb").textContent = `Workspace / ${title}`;
}

const observer = new IntersectionObserver(entries => {
    entries.forEach(entry => {
        if (entry.isIntersecting) setActiveSection(entry.target.id);
    });
}, { rootMargin: "-30% 0px -60% 0px" });

document.querySelectorAll(".page-section").forEach(section => observer.observe(section));

// ---------- Drag and drop ----------

function setupDragDrop(area, input) {
    area.addEventListener("dragover", event => {
        event.preventDefault();
        area.style.borderColor = "#237a45";
    });

    area.addEventListener("dragleave", () => {
        area.style.borderColor = "#c8d8cc";
    });

    area.addEventListener("drop", event => {
        event.preventDefault();
        area.style.borderColor = "#c8d8cc";

        const file = event.dataTransfer.files[0];
        if (!file) return;

        const dataTransfer = new DataTransfer();
        dataTransfer.items.add(file);
        input.files = dataTransfer.files;
        input.dispatchEvent(new Event("change"));
    });
}

setupDragDrop(document.getElementById("imageDropArea"), imageInput);
setupDragDrop(document.getElementById("videoDropArea"), videoInput);

// ---------- Start ----------

loadSaved();
updateDashboard();
renderHistory();

const recordBtn = document.getElementById('recordBtn');
const status = document.getElementById('status');
const visualizer = document.getElementById('visualizer');

let mediaRecorder;
let audioChunks = [];

// 1. Setup Audio Recording
navigator.mediaDevices.getUserMedia({ audio: true })
    .then(stream => {
        mediaRecorder = new MediaRecorder(stream, { mimeType: 'audio/webm' });

        mediaRecorder.ondataavailable = event => {
            audioChunks.push(event.data);
        };

        mediaRecorder.onstop = sendAudioToBackend;
    })
    .catch(err => console.error("Mic error:", err));

// 2. Button Logic (Hold to Talk)
recordBtn.addEventListener('mousedown', () => {
    audioChunks = [];
    mediaRecorder.start();
    recordBtn.classList.add('recording');
    status.innerText = "Listening macha...";
});

recordBtn.addEventListener('mouseup', () => {
    mediaRecorder.stop();
    recordBtn.classList.remove('recording');
    status.innerText = "Thinking...";
    visualizer.classList.add('active');
});

// 3. Send to Backend
async function sendAudioToBackend() {
    const audioBlob = new Blob(audioChunks, { type: 'audio/webm' });
    const formData = new FormData();
    formData.append("file", audioBlob, "recording.webm");

    try {
        const response = await fetch('http://localhost:8001/talk', { // <--- Changed to 8001 {
            method: 'POST',
            body: formData
        });

        if (!response.ok) throw new Error("Backend error");

        // 4. Play Response
        const audioBlobResp = await response.blob();
        const audioUrl = URL.createObjectURL(audioBlobResp);
        const audio = new Audio(audioUrl);
        
        status.innerText = "Speaking...";
        audio.play();

        audio.onended = () => {
            status.innerText = "Press & Hold to Talk";
            visualizer.classList.remove('active');
        };

    } catch (error) {
        console.error(error);
        status.innerText = "Error macha! Check console.";
        visualizer.classList.remove('active');
    }
}
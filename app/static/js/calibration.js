let streamActive = false;
let panelExpanded = false;

function captureCalibrationFrame(camera) {
    const command = "CaptureFrame";
    sendCalibrationCommand(command, camera, (data) => {
        // document.getElementById('commandResult').innerText = data.message;
    });
}

function acceptCalibrationFrame(camera) {
    const command = "AcceptFrame";
    sendCalibrationCommand(command, camera, (data) => {
        // document.getElementById('commandResult').innerText = data.message;
    });
}

function rejectCalibrationFrame(camera) {
    const command = "RejectFrame";
    sendCalibrationCommand(command, camera, (data) => {
        // document.getElementById('commandResult').innerText = data.message;
    });
}

function runDistortionCalibration(camera) {
    const command = "PerformDistortionCalibration";
    sendCalibrationCommand(command, camera, (data) => {
        // document.getElementById('commandResult').innerText = data.message;
    });
}

function saveCalibration(camera) {
    const command = "SaveDistortionCalibration";
    sendCalibrationCommand(command, camera, (data) => {
        // document.getElementById('commandResult').innerText = data.message;
    });
}

function sendCalibrationCommand(action, camera, responseHandler) {
    fetch('/api/send_command', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ "commandID": "Calibrate", "action": action, "camera": camera})
    })
        .then(response => response.json())
        .then(data => {
            if (responseHandler) {
                responseHandler(data);
            }
        });
}

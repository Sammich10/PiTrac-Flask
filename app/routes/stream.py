import base64
import json
import logging
import queue
import threading
from contextlib import closing

import cv2
import numpy as np
from flask import Blueprint, Response, abort, current_app

from ..messages.external.CameraFrameMsg import CameraFrameMsg

bp = Blueprint("stream", __name__, url_prefix="/stream")

def camera_frames(connection):
    """Receive the latest frames for one client directly from the stream callbacks."""
    frames = queue.Queue(maxsize=1)
    frames_lock = threading.Lock()

    def frame_received(data):
        frame = CameraFrameMsg()
        frame.deserialize(data)
        print("Frame received for connection")
        with frames_lock:
            try:
                frames.get_nowait()
            except queue.Empty:
                pass
            print("Emplacing frame")
            frames.put_nowait(frame)

    connection.frame_received_callback(frame_received)
    try:
        while True:
            print("Waiting for frame")
            try:
                frame = frames.get(timeout=1.0)
            except queue.Empty:
                print("Frame wait timed out")
                continue
            print("Frame received, yielding JPEG data")
            image = jpeg_data(frame.image_data)
            if image is not None:
                yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + image + b"\r\n"
    finally:
        connection.remove_frame_callback(frame_received)


def jpeg_data(frame):
    if not isinstance(frame, bytes) or not frame:
        logging.warning("Empty or invalid camera frame")
        return None
    if frame.startswith(b"\xff\xd8"):
        return frame
    try:
        decoded = cv2.imdecode(np.frombuffer(frame, np.uint8), cv2.IMREAD_COLOR)
        if decoded is None:
            logging.warning("Could not decode camera frame")
            return None
        encoded, buffer = cv2.imencode(".jpg", decoded, [cv2.IMWRITE_JPEG_QUALITY, 85])
        if not encoded:
            logging.warning("Could not encode camera frame")
            return None
        return buffer.tobytes()
    except cv2.error:
        logging.exception("Could not convert camera frame")
        return None

def get_stream_connection(camera_id):
    if camera_id in ("0", "Camera_0", "stream1"):
        return current_app.stream_connection1
    if camera_id in ("1", "Camera_1", "stream2"):
        return current_app.stream_connection2
    abort(404, description=f"Unknown camera: {camera_id}")


@bp.route("/camera/<camera_id>")
def camera_feed(camera_id):
    current_app.logger.info("Starting video feed for camera: %s", camera_id)
    connection = get_stream_connection(camera_id)
    
    return Response(
        camera_frames(connection),
        mimetype="multipart/x-mixed-replace; boundary=frame",
        headers={"Cache-Control": "no-cache"},
    )
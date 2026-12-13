import base64
import json
import queue
import threading
import time
import unittest
import uuid

import zmq

from app import create_app
from app.messages.external.CameraFrameMsg import CameraFrameMsg


class StreamCallbackTests(unittest.TestCase):
    def test_multiple_viewers_and_sse_receive_frames_and_remove_callbacks(self):
        context = zmq.Context.instance()
        publisher = context.socket(zmq.PUB)
        address = f"inproc://stream-test-{uuid.uuid4()}"
        publisher.bind(address)
        self.addCleanup(publisher.close, 0)
        app = create_app({"Network": {"PiTrac": {}, "Flask": {}}})
        connections = (app.stream_connection1, app.stream_connection2)
        for connection, topic in zip(connections, ("stream1", "stream2")):
            connection.subscribe(topic, address)
            connection.await_frame()
            self.addCleanup(connection.unsubscribe, topic)

        results = queue.Queue()
        paths = ("/stream/camera0", "/stream/camera0", "/stream/camera1",
                 "/stream/sse/camera1", "/stream/camera/0")

        def read_response(path):
            try:
                client = app.test_client()
                response = client.get(path, buffered=False)
                try:
                    body = next(response.response)
                    while b'"keepalive"' in body:
                        body = next(response.response)
                    results.put((path, response.content_type, body))
                finally:
                    response.close()
            except Exception as exc:
                results.put((path, None, exc))

        threads = [threading.Thread(target=read_response, args=(path,), daemon=True)
                   for path in paths]
        for thread in threads:
            thread.start()

        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            with connections[0]._callbacks_lock:
                count = len(connections[0]._frame_callbacks)
            if count == len(paths):
                break
            time.sleep(0.01)
        self.assertEqual(count, len(paths))

        camera0 = CameraFrameMsg(camera_id="Camera_0", image_data=b"\xff\xd8camera0")
        camera1 = CameraFrameMsg(camera_id="Camera_1", image_data=b"\xff\xd8camera1",
                                 frame_number=17)
        numeric = CameraFrameMsg(camera_id="0", image_data=b"\xff\xd8numeric")
        received = []
        deadline = time.monotonic() + 5
        while len(received) < len(paths) and time.monotonic() < deadline:
            publisher.send_multipart([b"stream1", camera0.serialize()])
            publisher.send_multipart([b"stream2", camera1.serialize()])
            publisher.send_multipart([b"stream1", numeric.serialize()])
            while not results.empty():
                received.append(results.get_nowait())
            time.sleep(0.02)
        self.assertEqual(len(received), len(paths))
        for path, content_type, body in received:
            self.assertNotIsInstance(body, Exception)
            if path == "/stream/sse/camera1":
                self.assertIn("text/event-stream", content_type)
                data = json.loads(body.decode()[len("data: "):])
                self.assertEqual(data["metadata"]["frame_number"], 17)
                self.assertEqual(base64.b64decode(data["image"].split(",", 1)[1]),
                                 camera1.image_data)
            else:
                self.assertIn("multipart/x-mixed-replace", content_type)
                expected = (numeric.image_data if path == "/stream/camera/0"
                            else camera1.image_data if path == "/stream/camera1"
                            else camera0.image_data)
                self.assertIn(expected, body)

        for thread in threads:
            thread.join(timeout=3)
            self.assertFalse(thread.is_alive())
        for connection in connections:
            with connection._callbacks_lock:
                self.assertFalse(connection._frame_callbacks)


if __name__ == "__main__":
    unittest.main()

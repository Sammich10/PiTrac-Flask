"""Receive PiTrac video frames from a ZMQ publisher."""

import logging
import threading
from typing import Any, Callable, Dict, List, Optional

import zmq


class StreamConnectionService:
    def __init__(
        self,
        config: Optional[Dict[str, Any]] = None,
        zmq_context: Optional[zmq.Context] = None,
    ):
        self.config = config
        self.zmq_context = zmq_context if zmq_context is not None else zmq.Context.instance()
        self._frame_callbacks: List[Callable[[bytes], None]] = []
        self._callbacks_lock = threading.Lock()
        self.hostname = (config.get("hostname") or config.get("IP")) if config else None
        self.port = config.get("stream_port") if config else None
        self.address = f"tcp://{self.hostname}:{self.port}" if self.hostname and self.port else None
        self._stream_name: Optional[str] = None
        self._address: Optional[str] = None
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()

    def subscribe(self, stream_name: str, address: Optional[str] = None) -> None:
        connect_address = address or self.address
        if not stream_name or not connect_address:
            raise ValueError("A stream name and publisher address are required")
        with self._lock:
            if self._thread and self._thread.is_alive():
                if (stream_name, connect_address) != (self._stream_name, self._address):
                    raise RuntimeError("Stop the existing subscription before changing it")
                return
            self._stream_name = stream_name
            self._address = connect_address

    def unsubscribe(self, stream_name: str) -> None:
        with self._lock:
            if stream_name != self._stream_name:
                return
            self._stop.set()
            if self._thread:
                self._thread.join()
                self._thread = None
            self._stream_name = None
            self._address = None

    def frame_received_callback(self, callback_function: Callable[[bytes], None]) -> None:
        """Register a callback for serialized frame payloads."""
        print("Registering frame callback:", callback_function)
        with self._callbacks_lock:
            if callback_function not in self._frame_callbacks:
                self._frame_callbacks.append(callback_function)

    def remove_frame_callback(self, callback_function: Callable[[bytes], None]) -> None:
        """Remove a previously registered frame callback."""
        with self._callbacks_lock:
            if callback_function in self._frame_callbacks:
                self._frame_callbacks.remove(callback_function)

    def await_frame(self) -> None:
        with self._lock:
            if self._thread and self._thread.is_alive():
                return
            if self._stream_name is None or self._address is None:
                raise RuntimeError("Subscribe before starting frame reception")
            self._stop.clear()
            ready = threading.Event()
            errors: List[Exception] = []
            self._thread = threading.Thread(
                target=self.receive_frames,
                args=(self._stream_name, self._address, ready, errors),
                daemon=True,
            )
            self._thread.start()
            ready.wait()
            if errors:
                self._thread.join()
                self._thread = None
                raise RuntimeError("Could not start stream subscriber") from errors[0]

    def stop_awaiting_frame(self) -> None:
        with self._lock:
            self._stop.set()
            if self._thread:
                self._thread.join()
                self._thread = None

    def receive_frames(
        self, stream_name: str, address: str, ready: threading.Event,
        errors: List[Exception],
    ) -> None:
        socket = None
        print("Starting frame reception for stream", stream_name)
        try:
            print("Creating socket for stream", stream_name)
            print("Connecting to address", address)
            socket = self.zmq_context.socket(zmq.SUB)
            socket.setsockopt_string(zmq.SUBSCRIBE, stream_name)
            socket.connect(address)
        except Exception as exc:
            errors.append(exc)
            if socket is not None:
                socket.close(linger=0)
            ready.set()
            return

        ready.set()
        try:
            while not self._stop.is_set():
                if not socket.poll(100):
                    continue
                # print("Socket poll has returned data for stream", stream_name)
                parts = socket.recv_multipart()
                if len(parts) != 2:
                    logging.error("Expected topic and frame for stream %s, got %d parts", stream_name, len(parts))
                    continue
                # print("Received topic", parts[0], "expected", stream_name.encode("utf-8"), "matching = ", parts[0] == stream_name.encode("utf-8"))
                if parts[0] != stream_name.encode("utf-8"):
                    continue
                with self._callbacks_lock:
                    callbacks = tuple(self._frame_callbacks)
                # print("Collected callbacks for stream", callbacks)
                for callback in callbacks:
                    try:
                        print("Invoking callback for stream", stream_name)
                        callback(parts[1])
                    except Exception:
                        logging.exception("Frame callback failed for stream %s", stream_name)
        except zmq.ZMQError:
            logging.exception("Frame reception failed for stream %s", stream_name)
        finally:
            socket.close(linger=0)

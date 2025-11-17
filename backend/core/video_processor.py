"""
Real-time Video Processing Pipeline
Handles video streams from webcams and IP cameras
"""
import cv2
import numpy as np
from typing import Optional, Generator, Tuple, List, Dict
import asyncio
from dataclasses import dataclass
from datetime import datetime
from loguru import logger
import queue
import threading


@dataclass
class DetectionResult:
    """Detection result for a single frame"""

    frame_id: int
    timestamp: datetime
    detections: List[Dict]
    frame: Optional[np.ndarray] = None


class VideoStream:
    """
    Video stream handler for webcam or IP camera
    Runs in separate thread for better performance
    """

    def __init__(
        self,
        source: Union[int, str],
        fps: int = 30,
        resolution: Tuple[int, int] = (1280, 720),
        buffer_size: int = 128,
    ):
        """
        Initialize video stream

        Args:
            source: Video source (0 for webcam, URL for IP camera)
            fps: Target frames per second
            resolution: Target resolution (width, height)
            buffer_size: Frame buffer size
        """
        self.source = source
        self.fps = fps
        self.resolution = resolution
        self.buffer_size = buffer_size

        self.stream = None
        self.frame_queue = queue.Queue(maxsize=buffer_size)
        self.stopped = False
        self.thread = None

        self.frame_count = 0
        self.start_time = None

        logger.info(f"Video stream initialized: {source} @ {fps}fps {resolution}")

    def start(self):
        """Start the video stream thread"""
        try:
            # Open video stream
            self.stream = cv2.VideoCapture(self.source)

            if not self.stream.isOpened():
                raise Exception(f"Failed to open video stream: {self.source}")

            # Set resolution
            self.stream.set(cv2.CAP_PROP_FRAME_WIDTH, self.resolution[0])
            self.stream.set(cv2.CAP_PROP_FRAME_HEIGHT, self.resolution[1])
            self.stream.set(cv2.CAP_PROP_FPS, self.fps)

            # Start thread
            self.stopped = False
            self.start_time = datetime.now()
            self.thread = threading.Thread(target=self._update, daemon=True)
            self.thread.start()

            logger.info(f"Video stream started: {self.source}")

        except Exception as e:
            logger.error(f"Error starting video stream: {e}")
            raise

    def _update(self):
        """Update thread - continuously read frames"""
        while not self.stopped:
            if not self.stream.isOpened():
                break

            ret, frame = self.stream.read()

            if not ret:
                logger.warning(f"Failed to read frame from {self.source}")
                continue

            self.frame_count += 1

            # Add to queue (drop old frames if full)
            if self.frame_queue.full():
                try:
                    self.frame_queue.get_nowait()
                except queue.Empty:
                    pass

            self.frame_queue.put(frame)

    def read(self) -> Optional[np.ndarray]:
        """
        Read a frame from the stream

        Returns:
            Frame or None
        """
        try:
            return self.frame_queue.get(timeout=1.0)
        except queue.Empty:
            return None

    def stop(self):
        """Stop the video stream"""
        self.stopped = True

        if self.thread:
            self.thread.join(timeout=2.0)

        if self.stream:
            self.stream.release()

        logger.info(f"Video stream stopped: {self.source}")

    @property
    def is_active(self) -> bool:
        """Check if stream is active"""
        return not self.stopped and self.stream is not None and self.stream.isOpened()

    @property
    def current_fps(self) -> float:
        """Calculate current FPS"""
        if self.start_time is None or self.frame_count == 0:
            return 0.0

        elapsed = (datetime.now() - self.start_time).total_seconds()
        return self.frame_count / elapsed if elapsed > 0 else 0.0


class VideoProcessor:
    """
    Real-time video processor
    Combines detection, recognition, and liveness in a pipeline
    """

    def __init__(
        self,
        face_detector,
        face_recognizer,
        antispoofing_system,
        database_embeddings: Dict[str, np.ndarray],
        recognition_threshold: float = 0.6,
    ):
        """
        Initialize video processor

        Args:
            face_detector: FaceDetector instance
            face_recognizer: FaceRecognizer instance
            antispoofing_system: AntiSpoofingSystem instance
            database_embeddings: Dictionary of known face embeddings
            recognition_threshold: Recognition confidence threshold
        """
        self.face_detector = face_detector
        self.face_recognizer = face_recognizer
        self.antispoofing = antispoofing_system
        self.database = database_embeddings
        self.recognition_threshold = recognition_threshold

        self.frame_count = 0
        self.processing_times = []

        logger.info("Video processor initialized")

    async def process_stream(
        self,
        video_stream: VideoStream,
        skip_frames: int = 1,
        save_snapshots: bool = False,
    ) -> Generator[DetectionResult, None, None]:
        """
        Process video stream in real-time

        Args:
            video_stream: VideoStream instance
            skip_frames: Process every Nth frame
            save_snapshots: Whether to save detection snapshots

        Yields:
            DetectionResult objects
        """
        frame_id = 0

        while video_stream.is_active:
            frame = video_stream.read()

            if frame is None:
                await asyncio.sleep(0.01)
                continue

            frame_id += 1

            # Skip frames for performance
            if frame_id % skip_frames != 0:
                continue

            # Process frame
            start_time = datetime.now()
            result = await self.process_frame(frame, frame_id)
            processing_time = (datetime.now() - start_time).total_seconds()

            self.processing_times.append(processing_time)

            # Keep only last 100 times
            if len(self.processing_times) > 100:
                self.processing_times = self.processing_times[-100:]

            yield result

    async def process_frame(
        self, frame: np.ndarray, frame_id: int
    ) -> DetectionResult:
        """
        Process a single frame

        Args:
            frame: Input frame
            frame_id: Frame identifier

        Returns:
            DetectionResult
        """
        detections = []

        try:
            # Step 1: Detect faces
            faces = self.face_detector.detect_faces(frame, return_face_images=True)

            for face in faces:
                detection = {
                    "bbox": face.bbox,
                    "confidence": face.confidence,
                    "person_id": None,
                    "person_name": None,
                    "recognition_score": 0.0,
                    "is_live": False,
                    "liveness_score": 0.0,
                    "liveness_details": {},
                }

                # Step 2: Check liveness
                if face.face_image is not None:
                    liveness_result = self.antispoofing.check_liveness(
                        face.face_image, face.landmarks
                    )

                    detection["is_live"] = liveness_result.is_live
                    detection["liveness_score"] = liveness_result.confidence
                    detection["liveness_details"] = (
                        liveness_result.details if liveness_result.details else {}
                    )

                    # Step 3: Recognize face (only if live)
                    if liveness_result.is_live:
                        embedding = self.face_recognizer.extract_embedding(
                            face.face_image
                        )

                        if embedding:
                            match = self.face_recognizer.identify(
                                embedding.embedding,
                                self.database,
                                threshold=self.recognition_threshold,
                            )

                            if match:
                                person_id, score = match
                                detection["person_id"] = person_id
                                detection["recognition_score"] = score
                                # In production, look up name from database
                                detection["person_name"] = f"User_{person_id}"

                detections.append(detection)

        except Exception as e:
            logger.error(f"Error processing frame {frame_id}: {e}")

        return DetectionResult(
            frame_id=frame_id,
            timestamp=datetime.now(),
            detections=detections,
            frame=frame if len(detections) > 0 else None,
        )

    @property
    def average_processing_time(self) -> float:
        """Get average processing time per frame"""
        if not self.processing_times:
            return 0.0
        return sum(self.processing_times) / len(self.processing_times)

    @property
    def processing_fps(self) -> float:
        """Get processing FPS"""
        avg_time = self.average_processing_time
        return 1.0 / avg_time if avg_time > 0 else 0.0

    def draw_results(
        self, frame: np.ndarray, detections: List[Dict]
    ) -> np.ndarray:
        """
        Draw detection results on frame

        Args:
            frame: Input frame
            detections: List of detection dictionaries

        Returns:
            Frame with drawn results
        """
        output = frame.copy()

        for det in detections:
            x, y, w, h = det["bbox"]

            # Choose color based on status
            if det["is_live"] and det["person_id"]:
                color = (0, 255, 0)  # Green - recognized and live
                status = f"{det['person_name']} ({det['recognition_score']:.2f})"
            elif det["is_live"]:
                color = (0, 255, 255)  # Yellow - live but unknown
                status = "Unknown (Live)"
            else:
                color = (0, 0, 255)  # Red - not live (spoof)
                status = "SPOOF DETECTED"

            # Draw bounding box
            cv2.rectangle(output, (x, y), (x + w, y + h), color, 2)

            # Draw status text
            cv2.putText(
                output,
                status,
                (x, y - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                color,
                2,
            )

            # Draw liveness score
            liveness_text = f"Live: {det['liveness_score']:.2f}"
            cv2.putText(
                output,
                liveness_text,
                (x, y + h + 20),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                color,
                1,
            )

        return output

"""
Face Detection Module
Supports multiple detection models: MTCNN, RetinaFace, YOLO
"""
import cv2
import numpy as np
from typing import List, Tuple, Optional, Dict
from dataclasses import dataclass
import torch
from mtcnn import MTCNN
from retinaface import RetinaFace
from loguru import logger


@dataclass
class FaceDetection:
    """Face detection result"""

    bbox: Tuple[int, int, int, int]  # x, y, w, h
    confidence: float
    landmarks: Optional[Dict[str, Tuple[int, int]]] = None
    face_image: Optional[np.ndarray] = None


class FaceDetector:
    """
    Multi-model face detector supporting MTCNN, RetinaFace, and YOLO
    """

    def __init__(
        self,
        model_name: str = "retinaface",
        device: str = "cuda" if torch.cuda.is_available() else "cpu",
        min_confidence: float = 0.85,
        min_face_size: int = 40,
    ):
        """
        Initialize face detector

        Args:
            model_name: Detection model to use ('mtcnn', 'retinaface', 'yolo')
            device: Device to run on ('cuda' or 'cpu')
            min_confidence: Minimum detection confidence
            min_face_size: Minimum face size in pixels
        """
        self.model_name = model_name.lower()
        self.device = device
        self.min_confidence = min_confidence
        self.min_face_size = min_face_size

        self.detector = self._load_detector()
        logger.info(
            f"Face detector initialized: {model_name} on {device} "
            f"(min_conf={min_confidence}, min_size={min_face_size})"
        )

    def _load_detector(self):
        """Load the specified detection model"""
        try:
            if self.model_name == "mtcnn":
                return MTCNN(
                    min_face_size=self.min_face_size,
                    device=self.device,
                )
            elif self.model_name == "retinaface":
                # RetinaFace will be loaded per-detection
                return "retinaface"
            elif self.model_name == "yolo":
                # YOLO face detection (would require ultralytics)
                logger.warning("YOLO detection not yet implemented, using RetinaFace")
                return "retinaface"
            else:
                logger.warning(f"Unknown model {self.model_name}, using RetinaFace")
                return "retinaface"
        except Exception as e:
            logger.error(f"Error loading detector {self.model_name}: {e}")
            logger.info("Falling back to RetinaFace")
            return "retinaface"

    def detect_faces(
        self, image: np.ndarray, return_face_images: bool = True
    ) -> List[FaceDetection]:
        """
        Detect faces in an image

        Args:
            image: Input image (BGR format)
            return_face_images: Whether to extract and return face crops

        Returns:
            List of FaceDetection objects
        """
        if image is None or image.size == 0:
            return []

        try:
            if self.model_name == "mtcnn":
                return self._detect_mtcnn(image, return_face_images)
            elif self.model_name == "retinaface":
                return self._detect_retinaface(image, return_face_images)
            else:
                return self._detect_retinaface(image, return_face_images)
        except Exception as e:
            logger.error(f"Error detecting faces: {e}")
            return []

    def _detect_mtcnn(
        self, image: np.ndarray, return_face_images: bool
    ) -> List[FaceDetection]:
        """Detect faces using MTCNN"""
        # Convert BGR to RGB
        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

        # Detect faces
        detections = self.detector.detect_faces(rgb_image)

        results = []
        for det in detections:
            confidence = det["confidence"]

            if confidence < self.min_confidence:
                continue

            # Extract bounding box
            x, y, w, h = det["box"]

            # Ensure positive dimensions
            if w <= 0 or h <= 0:
                continue

            # Filter by minimum face size
            if min(w, h) < self.min_face_size:
                continue

            # Extract landmarks
            landmarks = {
                "left_eye": tuple(det["keypoints"]["left_eye"]),
                "right_eye": tuple(det["keypoints"]["right_eye"]),
                "nose": tuple(det["keypoints"]["nose"]),
                "mouth_left": tuple(det["keypoints"]["mouth_left"]),
                "mouth_right": tuple(det["keypoints"]["mouth_right"]),
            }

            # Extract face image
            face_image = None
            if return_face_images:
                face_image = image[y : y + h, x : x + w].copy()

            results.append(
                FaceDetection(
                    bbox=(x, y, w, h),
                    confidence=confidence,
                    landmarks=landmarks,
                    face_image=face_image,
                )
            )

        return results

    def _detect_retinaface(
        self, image: np.ndarray, return_face_images: bool
    ) -> List[FaceDetection]:
        """Detect faces using RetinaFace"""
        try:
            # RetinaFace expects RGB
            rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

            # Detect faces
            detections = RetinaFace.detect_faces(rgb_image)

            if not isinstance(detections, dict):
                return []

            results = []
            for key, det in detections.items():
                confidence = det["score"]

                if confidence < self.min_confidence:
                    continue

                # Extract bounding box (x1, y1, x2, y2)
                x1, y1, x2, y2 = det["facial_area"]
                x, y, w, h = x1, y1, x2 - x1, y2 - y1

                # Filter by minimum face size
                if min(w, h) < self.min_face_size:
                    continue

                # Extract landmarks
                landmarks = {
                    "left_eye": tuple(map(int, det["landmarks"]["left_eye"])),
                    "right_eye": tuple(map(int, det["landmarks"]["right_eye"])),
                    "nose": tuple(map(int, det["landmarks"]["nose"])),
                    "mouth_left": tuple(map(int, det["landmarks"]["mouth_left"])),
                    "mouth_right": tuple(map(int, det["landmarks"]["mouth_right"])),
                }

                # Extract face image
                face_image = None
                if return_face_images:
                    # Add some padding
                    padding = int(min(w, h) * 0.1)
                    y1_pad = max(0, y - padding)
                    y2_pad = min(image.shape[0], y + h + padding)
                    x1_pad = max(0, x - padding)
                    x2_pad = min(image.shape[1], x + w + padding)

                    face_image = image[y1_pad:y2_pad, x1_pad:x2_pad].copy()

                results.append(
                    FaceDetection(
                        bbox=(x, y, w, h),
                        confidence=confidence,
                        landmarks=landmarks,
                        face_image=face_image,
                    )
                )

            return results

        except Exception as e:
            logger.error(f"RetinaFace detection error: {e}")
            return []

    def align_face(
        self, image: np.ndarray, landmarks: Dict[str, Tuple[int, int]], size: int = 112
    ) -> Optional[np.ndarray]:
        """
        Align face using landmarks (5-point alignment)

        Args:
            image: Input image
            landmarks: Facial landmarks dictionary
            size: Output size (default 112x112 for most models)

        Returns:
            Aligned face image
        """
        try:
            # Get eye coordinates
            left_eye = np.array(landmarks["left_eye"])
            right_eye = np.array(landmarks["right_eye"])

            # Calculate angle
            dY = right_eye[1] - left_eye[1]
            dX = right_eye[0] - left_eye[0]
            angle = np.degrees(np.arctan2(dY, dX))

            # Calculate center point between eyes
            eye_center = ((left_eye[0] + right_eye[0]) // 2,
                         (left_eye[1] + right_eye[1]) // 2)

            # Get rotation matrix
            M = cv2.getRotationMatrix2D(eye_center, angle, scale=1.0)

            # Calculate desired eye position
            desired_left_eye = (0.35, 0.35)
            desired_right_eye_x = 1.0 - desired_left_eye[0]

            # Calculate distance between eyes
            dist = np.sqrt((dX ** 2) + (dY ** 2))
            desired_dist = desired_right_eye_x - desired_left_eye[0]
            desired_dist *= size
            scale = desired_dist / dist

            # Update rotation matrix
            M = cv2.getRotationMatrix2D(eye_center, angle, scale)

            # Calculate translation
            tX = size * 0.5
            tY = size * desired_left_eye[1]
            M[0, 2] += tX - eye_center[0]
            M[1, 2] += tY - eye_center[1]

            # Apply affine transformation
            aligned = cv2.warpAffine(
                image, M, (size, size), flags=cv2.INTER_CUBIC
            )

            return aligned

        except Exception as e:
            logger.error(f"Face alignment error: {e}")
            return None

    @staticmethod
    def draw_detections(
        image: np.ndarray,
        detections: List[FaceDetection],
        draw_landmarks: bool = True,
    ) -> np.ndarray:
        """
        Draw detection results on image

        Args:
            image: Input image
            detections: List of detections
            draw_landmarks: Whether to draw facial landmarks

        Returns:
            Image with drawn detections
        """
        output = image.copy()

        for det in detections:
            x, y, w, h = det.bbox

            # Draw bounding box
            color = (0, 255, 0)  # Green
            cv2.rectangle(output, (x, y), (x + w, y + h), color, 2)

            # Draw confidence
            conf_text = f"{det.confidence:.2f}"
            cv2.putText(
                output,
                conf_text,
                (x, y - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                color,
                2,
            )

            # Draw landmarks
            if draw_landmarks and det.landmarks:
                for name, (lx, ly) in det.landmarks.items():
                    cv2.circle(output, (lx, ly), 2, (0, 0, 255), -1)

        return output

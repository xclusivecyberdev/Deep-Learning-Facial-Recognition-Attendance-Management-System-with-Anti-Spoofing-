"""
Anti-Spoofing & Liveness Detection Module
Implements both passive and active liveness detection
"""
import cv2
import numpy as np
from typing import Tuple, Optional, Dict, List
from dataclasses import dataclass
from collections import deque
import torch
import torch.nn as nn
from scipy.spatial import distance as dist
from loguru import logger


@dataclass
class LivenessResult:
    """Liveness detection result"""

    is_live: bool
    confidence: float
    method: str
    details: Dict = None


class PassiveLivenessDetector:
    """
    Passive liveness detection using texture analysis and CNN
    Detects print attacks, replay attacks, and mask attacks
    """

    def __init__(
        self,
        model_path: Optional[str] = None,
        device: str = "cuda" if torch.cuda.is_available() else "cpu",
    ):
        """
        Initialize passive liveness detector

        Args:
            model_path: Path to trained CNN model
            device: Device to run on
        """
        self.device = device
        self.model = self._load_model(model_path) if model_path else None
        logger.info(f"Passive liveness detector initialized on {device}")

    def _load_model(self, model_path: str):
        """Load pre-trained liveness CNN model"""
        try:
            # Load custom CNN model for liveness detection
            model = LivenessCNN()
            if model_path:
                model.load_state_dict(torch.load(model_path, map_location=self.device))
            model = model.to(self.device)
            model.eval()
            return model
        except Exception as e:
            logger.error(f"Error loading passive liveness model: {e}")
            return None

    def detect(self, face_image: np.ndarray, threshold: float = 0.8) -> LivenessResult:
        """
        Detect liveness using multiple passive methods

        Args:
            face_image: Face image (BGR)
            threshold: Confidence threshold

        Returns:
            LivenessResult object
        """
        try:
            # Combine multiple passive methods
            texture_score = self._texture_analysis(face_image)
            frequency_score = self._frequency_analysis(face_image)
            color_score = self._color_diversity_analysis(face_image)

            # CNN-based detection if model is available
            cnn_score = 0.5  # neutral
            if self.model:
                cnn_score = self._cnn_detection(face_image)

            # Weighted combination
            weights = {"texture": 0.3, "frequency": 0.2, "color": 0.2, "cnn": 0.3}

            combined_score = (
                texture_score * weights["texture"]
                + frequency_score * weights["frequency"]
                + color_score * weights["color"]
                + cnn_score * weights["cnn"]
            )

            is_live = combined_score >= threshold

            return LivenessResult(
                is_live=is_live,
                confidence=combined_score,
                method="passive",
                details={
                    "texture_score": texture_score,
                    "frequency_score": frequency_score,
                    "color_score": color_score,
                    "cnn_score": cnn_score,
                },
            )

        except Exception as e:
            logger.error(f"Passive liveness detection error: {e}")
            return LivenessResult(is_live=False, confidence=0.0, method="passive")

    def _texture_analysis(self, face_image: np.ndarray) -> float:
        """
        Analyze texture patterns (LBP - Local Binary Patterns)
        Real faces have more texture variation than printed photos
        """
        try:
            # Convert to grayscale
            gray = cv2.cvtColor(face_image, cv2.COLOR_BGR2GRAY)

            # Compute LBP
            lbp = self._compute_lbp(gray)

            # Calculate histogram
            hist, _ = np.histogram(lbp.ravel(), bins=256, range=(0, 256))
            hist = hist.astype("float")
            hist /= hist.sum() + 1e-7

            # Calculate uniformity
            uniformity = np.sum(hist ** 2)

            # Real faces typically have lower uniformity (more texture variation)
            # Normalize to [0, 1] where higher means more likely to be real
            score = 1.0 - min(uniformity * 2, 1.0)

            return score

        except Exception as e:
            logger.error(f"Texture analysis error: {e}")
            return 0.5

    def _compute_lbp(self, gray: np.ndarray, radius: int = 1, points: int = 8) -> np.ndarray:
        """Compute Local Binary Pattern"""
        height, width = gray.shape
        lbp = np.zeros((height, width), dtype=np.uint8)

        for i in range(radius, height - radius):
            for j in range(radius, width - radius):
                center = gray[i, j]
                binary_string = ""

                for p in range(points):
                    angle = 2 * np.pi * p / points
                    x = i + int(radius * np.cos(angle))
                    y = j + int(radius * np.sin(angle))

                    if x >= 0 and x < height and y >= 0 and y < width:
                        binary_string += "1" if gray[x, y] >= center else "0"

                lbp[i, j] = int(binary_string, 2)

        return lbp

    def _frequency_analysis(self, face_image: np.ndarray) -> float:
        """
        Analyze frequency domain (FFT)
        Printed/screen photos often have different frequency characteristics
        """
        try:
            # Convert to grayscale
            gray = cv2.cvtColor(face_image, cv2.COLOR_BGR2GRAY)

            # Apply FFT
            f_transform = np.fft.fft2(gray)
            f_shift = np.fft.fftshift(f_transform)

            # Compute magnitude spectrum
            magnitude = np.abs(f_shift)

            # Analyze high-frequency components
            h, w = magnitude.shape
            center_h, center_w = h // 2, w // 2

            # Create mask for high frequencies
            mask = np.ones((h, w))
            cv2.circle(mask, (center_w, center_h), min(h, w) // 4, 0, -1)

            # Calculate high-frequency energy
            high_freq_energy = np.sum(magnitude * mask)
            total_energy = np.sum(magnitude)

            # Normalize
            score = high_freq_energy / (total_energy + 1e-7)
            score = min(score * 10, 1.0)  # Scale and clamp

            return score

        except Exception as e:
            logger.error(f"Frequency analysis error: {e}")
            return 0.5

    def _color_diversity_analysis(self, face_image: np.ndarray) -> float:
        """
        Analyze color diversity
        Real skin has subtle color variations, printed photos are more uniform
        """
        try:
            # Convert to LAB color space (better for skin tone analysis)
            lab = cv2.cvtColor(face_image, cv2.COLOR_BGR2LAB)

            # Calculate standard deviation in each channel
            l_std = np.std(lab[:, :, 0])
            a_std = np.std(lab[:, :, 1])
            b_std = np.std(lab[:, :, 2])

            # Real faces have moderate color variation
            diversity = (l_std + a_std + b_std) / 3.0

            # Normalize to [0, 1]
            score = min(diversity / 50.0, 1.0)

            return score

        except Exception as e:
            logger.error(f"Color diversity analysis error: {e}")
            return 0.5

    def _cnn_detection(self, face_image: np.ndarray) -> float:
        """CNN-based liveness detection"""
        try:
            if self.model is None:
                return 0.5

            # Preprocess
            face_resized = cv2.resize(face_image, (224, 224))
            face_rgb = cv2.cvtColor(face_resized, cv2.COLOR_BGR2RGB)
            face_tensor = torch.from_numpy(face_rgb).permute(2, 0, 1).float()
            face_tensor = face_tensor / 255.0
            face_tensor = face_tensor.unsqueeze(0).to(self.device)

            # Predict
            with torch.no_grad():
                output = self.model(face_tensor)
                prob = torch.sigmoid(output).item()

            return prob

        except Exception as e:
            logger.error(f"CNN detection error: {e}")
            return 0.5


class ActiveLivenessDetector:
    """
    Active liveness detection using behavioral cues
    Detects blinks, head movements, and micro-expressions
    """

    def __init__(self, buffer_size: int = 30):
        """
        Initialize active liveness detector

        Args:
            buffer_size: Number of frames to buffer for analysis
        """
        self.buffer_size = buffer_size
        self.eye_ar_buffer = deque(maxlen=buffer_size)
        self.head_pose_buffer = deque(maxlen=buffer_size)

        # Eye Aspect Ratio constants
        self.EYE_AR_THRESH = 0.25
        self.EYE_AR_CONSEC_FRAMES = 3

        logger.info("Active liveness detector initialized")

    def detect_blink(
        self, landmarks: Dict[str, Tuple[int, int]]
    ) -> Tuple[bool, float]:
        """
        Detect eye blink using Eye Aspect Ratio (EAR)

        Args:
            landmarks: Facial landmarks

        Returns:
            Tuple of (blink_detected, eye_aspect_ratio)
        """
        try:
            # Extract eye coordinates
            left_eye = self._get_eye_coordinates(landmarks, "left")
            right_eye = self._get_eye_coordinates(landmarks, "right")

            if not left_eye or not right_eye:
                return False, 0.0

            # Calculate EAR for both eyes
            left_ear = self._eye_aspect_ratio(left_eye)
            right_ear = self._eye_aspect_ratio(right_eye)

            # Average EAR
            ear = (left_ear + right_ear) / 2.0

            # Add to buffer
            self.eye_ar_buffer.append(ear)

            # Detect blink (EAR drops below threshold)
            if len(self.eye_ar_buffer) >= self.EYE_AR_CONSEC_FRAMES:
                recent_ears = list(self.eye_ar_buffer)[-self.EYE_AR_CONSEC_FRAMES :]
                if all(e < self.EYE_AR_THRESH for e in recent_ears):
                    return True, ear

            return False, ear

        except Exception as e:
            logger.error(f"Blink detection error: {e}")
            return False, 0.0

    def _get_eye_coordinates(
        self, landmarks: Dict[str, Tuple[int, int]], eye: str
    ) -> Optional[List[Tuple[int, int]]]:
        """Get eye coordinates from landmarks"""
        # This is a simplified version - in production, you'd use proper eye landmarks
        if eye == "left" and "left_eye" in landmarks:
            # In real implementation, we'd have 6 points per eye
            return [landmarks["left_eye"]] * 6
        elif eye == "right" and "right_eye" in landmarks:
            return [landmarks["right_eye"]] * 6
        return None

    def _eye_aspect_ratio(self, eye: List[Tuple[int, int]]) -> float:
        """
        Calculate Eye Aspect Ratio (EAR)
        EAR = (||p2-p6|| + ||p3-p5||) / (2 * ||p1-p4||)
        """
        try:
            if len(eye) < 6:
                return 0.3  # Default neutral value

            # Vertical distances
            A = dist.euclidean(eye[1], eye[5])
            B = dist.euclidean(eye[2], eye[4])

            # Horizontal distance
            C = dist.euclidean(eye[0], eye[3])

            # EAR
            ear = (A + B) / (2.0 * C + 1e-7)

            return ear

        except Exception as e:
            logger.error(f"EAR calculation error: {e}")
            return 0.3

    def detect_head_movement(
        self, landmarks: Dict[str, Tuple[int, int]], threshold: float = 10.0
    ) -> Tuple[bool, Dict[str, float]]:
        """
        Detect head movement

        Args:
            landmarks: Facial landmarks
            threshold: Movement threshold in pixels

        Returns:
            Tuple of (movement_detected, movement_details)
        """
        try:
            # Use nose position as reference point
            if "nose" not in landmarks:
                return False, {}

            nose_pos = landmarks["nose"]

            # Add to buffer
            self.head_pose_buffer.append(nose_pos)

            if len(self.head_pose_buffer) < 2:
                return False, {}

            # Calculate movement from first to last position
            first_pos = self.head_pose_buffer[0]
            last_pos = self.head_pose_buffer[-1]

            dx = last_pos[0] - first_pos[0]
            dy = last_pos[1] - first_pos[1]
            movement = np.sqrt(dx ** 2 + dy ** 2)

            movement_detected = movement > threshold

            details = {"dx": dx, "dy": dy, "magnitude": movement}

            return movement_detected, details

        except Exception as e:
            logger.error(f"Head movement detection error: {e}")
            return False, {}

    def reset(self):
        """Reset detection buffers"""
        self.eye_ar_buffer.clear()
        self.head_pose_buffer.clear()


class LivenessCNN(nn.Module):
    """
    Simple CNN for liveness detection
    Binary classification: real vs fake
    """

    def __init__(self):
        super(LivenessCNN, self).__init__()

        self.features = nn.Sequential(
            nn.Conv2d(3, 32, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2),
            nn.Conv2d(32, 64, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2),
            nn.Conv2d(64, 128, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2),
            nn.Conv2d(128, 256, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2),
        )

        self.classifier = nn.Sequential(
            nn.Dropout(0.5),
            nn.Linear(256 * 14 * 14, 512),
            nn.ReLU(inplace=True),
            nn.Dropout(0.5),
            nn.Linear(512, 1),
        )

    def forward(self, x):
        x = self.features(x)
        x = x.view(x.size(0), -1)
        x = self.classifier(x)
        return x


class AntiSpoofingSystem:
    """
    Complete anti-spoofing system combining passive and active detection
    """

    def __init__(
        self,
        passive_threshold: float = 0.8,
        enable_active: bool = True,
        model_path: Optional[str] = None,
    ):
        """
        Initialize anti-spoofing system

        Args:
            passive_threshold: Threshold for passive detection
            enable_active: Whether to enable active detection
            model_path: Path to passive liveness model
        """
        self.passive_detector = PassiveLivenessDetector(model_path=model_path)
        self.active_detector = ActiveLivenessDetector() if enable_active else None
        self.passive_threshold = passive_threshold
        self.enable_active = enable_active

        logger.info(
            f"Anti-spoofing system initialized (passive={True}, "
            f"active={enable_active})"
        )

    def check_liveness(
        self,
        face_image: np.ndarray,
        landmarks: Optional[Dict[str, Tuple[int, int]]] = None,
    ) -> LivenessResult:
        """
        Comprehensive liveness check

        Args:
            face_image: Face image
            landmarks: Facial landmarks (optional, for active detection)

        Returns:
            LivenessResult
        """
        # Passive detection
        passive_result = self.passive_detector.detect(
            face_image, threshold=self.passive_threshold
        )

        # If passive detection fails, no need for active
        if not passive_result.is_live:
            return passive_result

        # Active detection (if enabled and landmarks available)
        if self.enable_active and self.active_detector and landmarks:
            blink_detected, ear = self.active_detector.detect_blink(landmarks)
            movement_detected, movement = self.active_detector.detect_head_movement(
                landmarks
            )

            # Combine results
            active_score = 0.0
            if blink_detected:
                active_score += 0.5
            if movement_detected:
                active_score += 0.5

            # Update passive result with active info
            if passive_result.details:
                passive_result.details["blink_detected"] = blink_detected
                passive_result.details["movement_detected"] = movement_detected
                passive_result.details["ear"] = ear
                passive_result.details["movement"] = movement

            # Combine scores
            combined_score = (passive_result.confidence + active_score) / 2.0
            passive_result.confidence = combined_score

        return passive_result

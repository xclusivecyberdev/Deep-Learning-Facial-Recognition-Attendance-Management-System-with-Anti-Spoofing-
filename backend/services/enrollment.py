"""
User Enrollment Service
Handles registration of new users and their face embeddings
"""
import cv2
import numpy as np
from typing import List, Optional, Dict, Tuple
from datetime import datetime
from loguru import logger

from backend.core.face_detection import FaceDetector
from backend.core.face_recognition import FaceRecognizer
from backend.core.anti_spoofing import AntiSpoofingSystem
from backend.utils.encryption import EncryptionManager


class EnrollmentService:
    """
    Handles user enrollment with face capture and embedding extraction
    """

    def __init__(
        self,
        face_detector: FaceDetector,
        face_recognizer: FaceRecognizer,
        antispoofing: AntiSpoofingSystem,
        encryption_manager: EncryptionManager,
        min_quality_score: float = 0.8,
        required_images: int = 5,
    ):
        """
        Initialize enrollment service

        Args:
            face_detector: Face detector instance
            face_recognizer: Face recognizer instance
            antispoofing: Anti-spoofing system instance
            encryption_manager: Encryption manager instance
            min_quality_score: Minimum quality score for face images
            required_images: Number of face images required for enrollment
        """
        self.detector = face_detector
        self.recognizer = face_recognizer
        self.antispoofing = antispoofing
        self.encryption = encryption_manager
        self.min_quality_score = min_quality_score
        self.required_images = required_images

        logger.info(
            f"Enrollment service initialized (min_quality={min_quality_score}, "
            f"required_images={required_images})"
        )

    async def enroll_user(
        self,
        user_data: Dict,
        face_images: List[np.ndarray],
        check_liveness: bool = True,
    ) -> Tuple[bool, Dict]:
        """
        Enroll a new user

        Args:
            user_data: User information dictionary
            face_images: List of face images from different angles
            check_liveness: Whether to perform liveness check

        Returns:
            Tuple of (success, result_data)
        """
        try:
            logger.info(f"Starting enrollment for user: {user_data.get('email')}")

            # Validate number of images
            if len(face_images) < self.required_images:
                return False, {
                    "error": f"Insufficient images. Required: {self.required_images}, "
                    f"Provided: {len(face_images)}"
                }

            # Process each image
            valid_embeddings = []
            quality_scores = []
            liveness_scores = []

            for idx, image in enumerate(face_images):
                logger.info(f"Processing image {idx + 1}/{len(face_images)}")

                # Detect face
                faces = self.detector.detect_faces(image, return_face_images=True)

                if not faces or len(faces) == 0:
                    logger.warning(f"No face detected in image {idx + 1}")
                    continue

                if len(faces) > 1:
                    logger.warning(f"Multiple faces detected in image {idx + 1}")
                    continue

                face = faces[0]

                # Calculate quality score
                quality = self._calculate_quality(face, image)
                quality_scores.append(quality)

                if quality < self.min_quality_score:
                    logger.warning(
                        f"Image {idx + 1} quality too low: {quality:.2f} < "
                        f"{self.min_quality_score}"
                    )
                    continue

                # Check liveness
                if check_liveness:
                    liveness_result = self.antispoofing.check_liveness(
                        face.face_image, face.landmarks
                    )
                    liveness_scores.append(liveness_result.confidence)

                    if not liveness_result.is_live:
                        logger.warning(
                            f"Liveness check failed for image {idx + 1}: "
                            f"{liveness_result.confidence:.2f}"
                        )
                        return False, {
                            "error": "Liveness check failed. Please ensure you're "
                            "using a live camera feed, not a photo."
                        }

                # Extract embedding
                embedding_result = self.recognizer.extract_embedding(face.face_image)

                if embedding_result:
                    valid_embeddings.append(embedding_result.embedding)
                    logger.info(
                        f"Image {idx + 1} processed successfully "
                        f"(quality={quality:.2f})"
                    )

            # Validate we have enough valid embeddings
            if len(valid_embeddings) < self.required_images:
                return False, {
                    "error": f"Insufficient valid face images. Required: "
                    f"{self.required_images}, Valid: {len(valid_embeddings)}"
                }

            # Calculate average embedding
            avg_embedding = np.mean(valid_embeddings, axis=0)

            # Normalize
            avg_embedding = avg_embedding / (np.linalg.norm(avg_embedding) + 1e-7)

            # Serialize and encrypt embedding
            embedding_str = self.recognizer.serialize_embedding(avg_embedding)
            encrypted_embedding = self.encryption.encrypt(embedding_str)

            # Prepare result
            result = {
                "embedding": encrypted_embedding,
                "embedding_version": "v1",
                "num_images_processed": len(face_images),
                "num_valid_images": len(valid_embeddings),
                "average_quality": np.mean(quality_scores) if quality_scores else 0.0,
                "average_liveness": (
                    np.mean(liveness_scores) if liveness_scores else 0.0
                ),
                "enrolled_at": datetime.utcnow().isoformat(),
            }

            logger.info(
                f"User enrollment successful: {user_data.get('email')} "
                f"(valid_images={len(valid_embeddings)})"
            )

            return True, result

        except Exception as e:
            logger.error(f"Enrollment error: {e}")
            return False, {"error": str(e)}

    def _calculate_quality(self, face, image: np.ndarray) -> float:
        """
        Calculate face image quality score

        Args:
            face: Face detection result
            image: Original image

        Returns:
            Quality score (0-1)
        """
        try:
            scores = []

            # 1. Detection confidence
            scores.append(face.confidence)

            # 2. Face size (larger is better, up to a point)
            x, y, w, h = face.bbox
            face_area = w * h
            image_area = image.shape[0] * image.shape[1]
            size_ratio = face_area / image_area
            size_score = min(size_ratio * 10, 1.0)  # Optimal around 10% of image
            scores.append(size_score)

            # 3. Sharpness (Laplacian variance)
            if face.face_image is not None:
                gray = cv2.cvtColor(face.face_image, cv2.COLOR_BGR2GRAY)
                laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
                sharpness_score = min(laplacian_var / 500.0, 1.0)
                scores.append(sharpness_score)

            # 4. Brightness (not too dark, not too bright)
            if face.face_image is not None:
                gray = cv2.cvtColor(face.face_image, cv2.COLOR_BGR2GRAY)
                brightness = np.mean(gray)
                # Optimal brightness around 100-150
                brightness_score = 1.0 - abs(brightness - 125) / 125.0
                brightness_score = max(0, brightness_score)
                scores.append(brightness_score)

            # Calculate weighted average
            weights = [0.3, 0.2, 0.3, 0.2]  # Confidence, size, sharpness, brightness
            quality = sum(s * w for s, w in zip(scores, weights))

            return quality

        except Exception as e:
            logger.error(f"Quality calculation error: {e}")
            return 0.0

    async def update_enrollment(
        self, user_id: str, face_images: List[np.ndarray]
    ) -> Tuple[bool, Dict]:
        """
        Update user's face embedding

        Args:
            user_id: User ID
            face_images: New face images

        Returns:
            Tuple of (success, result_data)
        """
        # Similar to enroll_user, but updates existing user
        logger.info(f"Updating enrollment for user: {user_id}")

        user_data = {"user_id": user_id}
        return await self.enroll_user(user_data, face_images)

    def decrypt_embedding(self, encrypted_embedding: str) -> np.ndarray:
        """
        Decrypt and deserialize embedding

        Args:
            encrypted_embedding: Encrypted embedding string

        Returns:
            Numpy array embedding
        """
        try:
            embedding_str = self.encryption.decrypt(encrypted_embedding)
            embedding = self.recognizer.deserialize_embedding(embedding_str)
            return embedding
        except Exception as e:
            logger.error(f"Embedding decryption error: {e}")
            raise

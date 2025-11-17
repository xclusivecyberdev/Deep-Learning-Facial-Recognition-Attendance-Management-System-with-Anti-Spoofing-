"""
Face Recognition Module
Supports InsightFace (ArcFace), FaceNet, and custom models
"""
import cv2
import numpy as np
from typing import List, Optional, Tuple, Dict
import torch
import torch.nn.functional as F
from insightface.app import FaceAnalysis
from facenet_pytorch import InceptionResnetV1
from loguru import logger
from dataclasses import dataclass


@dataclass
class FaceEmbedding:
    """Face embedding result"""

    embedding: np.ndarray
    confidence: float
    model_version: str


class FaceRecognizer:
    """
    Face recognition using deep learning embeddings
    Supports InsightFace (ArcFace) and FaceNet
    """

    def __init__(
        self,
        model_name: str = "arcface",
        device: str = "cuda" if torch.cuda.is_available() else "cpu",
        embedding_size: int = 512,
    ):
        """
        Initialize face recognizer

        Args:
            model_name: Recognition model ('arcface', 'facenet', 'insightface')
            device: Device to run on
            embedding_size: Embedding vector size
        """
        self.model_name = model_name.lower()
        self.device = device
        self.embedding_size = embedding_size

        self.model = self._load_model()
        logger.info(
            f"Face recognizer initialized: {model_name} on {device} "
            f"(embedding_size={embedding_size})"
        )

    def _load_model(self):
        """Load the recognition model"""
        try:
            if self.model_name in ["arcface", "insightface"]:
                # InsightFace with ArcFace
                app = FaceAnalysis(
                    name="buffalo_l",
                    providers=["CUDAExecutionProvider", "CPUExecutionProvider"]
                    if self.device == "cuda"
                    else ["CPUExecutionProvider"],
                )
                app.prepare(ctx_id=0 if self.device == "cuda" else -1)
                return app

            elif self.model_name == "facenet":
                # FaceNet
                model = InceptionResnetV1(pretrained="vggface2").eval()
                if self.device == "cuda":
                    model = model.cuda()
                return model

            else:
                logger.warning(f"Unknown model {self.model_name}, using ArcFace")
                app = FaceAnalysis(
                    name="buffalo_l",
                    providers=["CUDAExecutionProvider", "CPUExecutionProvider"]
                    if self.device == "cuda"
                    else ["CPUExecutionProvider"],
                )
                app.prepare(ctx_id=0 if self.device == "cuda" else -1)
                return app

        except Exception as e:
            logger.error(f"Error loading model {self.model_name}: {e}")
            raise

    def extract_embedding(
        self, face_image: np.ndarray, align: bool = True
    ) -> Optional[FaceEmbedding]:
        """
        Extract face embedding from a face image

        Args:
            face_image: Cropped face image (BGR)
            align: Whether to align the face (if landmarks available)

        Returns:
            FaceEmbedding object or None
        """
        try:
            if face_image is None or face_image.size == 0:
                return None

            if self.model_name in ["arcface", "insightface"]:
                return self._extract_arcface(face_image)
            elif self.model_name == "facenet":
                return self._extract_facenet(face_image)
            else:
                return self._extract_arcface(face_image)

        except Exception as e:
            logger.error(f"Error extracting embedding: {e}")
            return None

    def _extract_arcface(self, face_image: np.ndarray) -> Optional[FaceEmbedding]:
        """Extract embedding using InsightFace/ArcFace"""
        try:
            # Convert BGR to RGB
            rgb_image = cv2.cvtColor(face_image, cv2.COLOR_BGR2RGB)

            # Detect and extract embedding
            faces = self.model.get(rgb_image)

            if not faces or len(faces) == 0:
                return None

            # Use the first detected face
            face = faces[0]

            # Get embedding (already L2 normalized)
            embedding = face.embedding

            # Get detection confidence
            confidence = float(face.det_score) if hasattr(face, "det_score") else 1.0

            return FaceEmbedding(
                embedding=embedding,
                confidence=confidence,
                model_version=f"{self.model_name}_v1",
            )

        except Exception as e:
            logger.error(f"ArcFace embedding extraction error: {e}")
            return None

    def _extract_facenet(self, face_image: np.ndarray) -> Optional[FaceEmbedding]:
        """Extract embedding using FaceNet"""
        try:
            # Resize to 160x160 (FaceNet input size)
            face_resized = cv2.resize(face_image, (160, 160))

            # Convert BGR to RGB
            face_rgb = cv2.cvtColor(face_resized, cv2.COLOR_BGR2RGB)

            # Normalize to [-1, 1]
            face_tensor = torch.from_numpy(face_rgb).permute(2, 0, 1).float()
            face_tensor = (face_tensor - 127.5) / 128.0

            # Add batch dimension
            face_tensor = face_tensor.unsqueeze(0)

            if self.device == "cuda":
                face_tensor = face_tensor.cuda()

            # Extract embedding
            with torch.no_grad():
                embedding = self.model(face_tensor)

            # Normalize
            embedding = F.normalize(embedding, p=2, dim=1)

            # Convert to numpy
            embedding = embedding.cpu().numpy()[0]

            return FaceEmbedding(
                embedding=embedding,
                confidence=1.0,  # FaceNet doesn't provide confidence
                model_version="facenet_v1",
            )

        except Exception as e:
            logger.error(f"FaceNet embedding extraction error: {e}")
            return None

    @staticmethod
    def compare_embeddings(
        embedding1: np.ndarray, embedding2: np.ndarray, metric: str = "cosine"
    ) -> float:
        """
        Compare two face embeddings

        Args:
            embedding1: First embedding
            embedding2: Second embedding
            metric: Similarity metric ('cosine', 'euclidean')

        Returns:
            Similarity score (higher is more similar for cosine, lower for euclidean)
        """
        try:
            if metric == "cosine":
                # Cosine similarity (range: -1 to 1, higher is more similar)
                similarity = np.dot(embedding1, embedding2) / (
                    np.linalg.norm(embedding1) * np.linalg.norm(embedding2)
                )
                return float(similarity)

            elif metric == "euclidean":
                # Euclidean distance (lower is more similar)
                distance = np.linalg.norm(embedding1 - embedding2)
                return float(distance)

            else:
                # Default to cosine
                similarity = np.dot(embedding1, embedding2) / (
                    np.linalg.norm(embedding1) * np.linalg.norm(embedding2)
                )
                return float(similarity)

        except Exception as e:
            logger.error(f"Error comparing embeddings: {e}")
            return 0.0

    def identify(
        self,
        query_embedding: np.ndarray,
        database_embeddings: Dict[str, np.ndarray],
        threshold: float = 0.6,
        metric: str = "cosine",
    ) -> Optional[Tuple[str, float]]:
        """
        Identify a person from a database of embeddings

        Args:
            query_embedding: Query face embedding
            database_embeddings: Dictionary of {person_id: embedding}
            threshold: Similarity threshold
            metric: Comparison metric

        Returns:
            Tuple of (person_id, similarity) or None if no match
        """
        try:
            best_match = None
            best_score = -1 if metric == "cosine" else float("inf")

            for person_id, db_embedding in database_embeddings.items():
                score = self.compare_embeddings(query_embedding, db_embedding, metric)

                # Check if this is the best match
                if metric == "cosine":
                    if score > best_score and score >= threshold:
                        best_score = score
                        best_match = person_id
                else:  # euclidean
                    if score < best_score and score <= threshold:
                        best_score = score
                        best_match = person_id

            if best_match:
                return (best_match, best_score)

            return None

        except Exception as e:
            logger.error(f"Error in identification: {e}")
            return None

    def verify(
        self,
        embedding1: np.ndarray,
        embedding2: np.ndarray,
        threshold: float = 0.6,
        metric: str = "cosine",
    ) -> Tuple[bool, float]:
        """
        Verify if two embeddings belong to the same person

        Args:
            embedding1: First embedding
            embedding2: Second embedding
            threshold: Verification threshold
            metric: Comparison metric

        Returns:
            Tuple of (is_same_person, similarity_score)
        """
        try:
            score = self.compare_embeddings(embedding1, embedding2, metric)

            if metric == "cosine":
                is_same = score >= threshold
            else:  # euclidean
                is_same = score <= threshold

            return (is_same, score)

        except Exception as e:
            logger.error(f"Error in verification: {e}")
            return (False, 0.0)

    @staticmethod
    def create_embedding_database(
        embeddings: List[Tuple[str, np.ndarray]]
    ) -> Dict[str, np.ndarray]:
        """
        Create an embedding database from a list of (id, embedding) tuples

        Args:
            embeddings: List of (person_id, embedding) tuples

        Returns:
            Dictionary of {person_id: embedding}
        """
        database = {}
        for person_id, embedding in embeddings:
            database[person_id] = embedding
        return database

    def batch_extract_embeddings(
        self, face_images: List[np.ndarray]
    ) -> List[Optional[FaceEmbedding]]:
        """
        Extract embeddings from multiple face images

        Args:
            face_images: List of face images

        Returns:
            List of FaceEmbedding objects (or None for failed extractions)
        """
        results = []
        for face_image in face_images:
            embedding = self.extract_embedding(face_image)
            results.append(embedding)
        return results

    @staticmethod
    def serialize_embedding(embedding: np.ndarray) -> str:
        """
        Serialize embedding to string for storage

        Args:
            embedding: Numpy array

        Returns:
            Base64 encoded string
        """
        import base64

        embedding_bytes = embedding.tobytes()
        return base64.b64encode(embedding_bytes).decode("utf-8")

    @staticmethod
    def deserialize_embedding(embedding_str: str, dtype=np.float32) -> np.ndarray:
        """
        Deserialize embedding from string

        Args:
            embedding_str: Base64 encoded string
            dtype: Data type of the embedding

        Returns:
            Numpy array
        """
        import base64

        embedding_bytes = base64.b64decode(embedding_str.encode("utf-8"))
        return np.frombuffer(embedding_bytes, dtype=dtype)

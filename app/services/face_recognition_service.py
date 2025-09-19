"""
Enhanced Face Recognition Service with Duplicate Detection.

This service handles:
- Face detection using OpenCV Haar Cascades
- Face embedding generation using LBPH or feature extraction
- Face similarity comparison for duplicate user detection
- Quality assessment and photo validation
"""
import cv2
import numpy as np
import base64
import logging
from PIL import Image
import io
from typing import Dict, Any, List, Tuple, Optional
from datetime import datetime

from app.utils import to_json_serializable

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FaceRecognitionService:
    """Enhanced face recognition service with duplicate detection capabilities."""
    
    def __init__(self):
        """Initialize face recognition components."""
        try:
            # Load Haar cascade for face detection
            self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
            
            # Face recognizer will use manual feature extraction instead of cv2.face
            # This avoids dependency on opencv-contrib-python
            
            # Face detection parameters
            self.min_face_size = (80, 80)
            self.quality_threshold = 50.0
            self.similarity_threshold = 0.75  # Cosine similarity threshold for duplicates
            self.distance_threshold = 100.0   # LBPH distance threshold for duplicates
            
            logger.info("Face recognition service initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize face recognition service: {str(e)}")
            raise
    
    def detect_and_extract_face(self, image_data: str) -> Dict[str, Any]:
        """
        Detect face in image and extract features for comparison.
        
        Args:
            image_data: Base64 encoded image string
            
        Returns:
            Dictionary containing face detection results and embeddings
        """
        try:
            # Decode image
            image_bytes = self._decode_image(image_data)
            image = cv2.imdecode(np.frombuffer(image_bytes, np.uint8), cv2.IMREAD_COLOR)
            
            if image is None:
                return {
                    'status': 'error',
                    'message': 'Invalid image format'
                }
            
            # Convert to grayscale for face detection
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # Detect faces using Haar Cascade
            faces = self.face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=5,
                minSize=self.min_face_size,
                flags=cv2.CASCADE_SCALE_IMAGE
            )
            
            # If no faces found with strict parameters, try more lenient detection
            if len(faces) == 0:
                faces = self.face_cascade.detectMultiScale(
                    gray,
                    scaleFactor=1.05,
                    minNeighbors=3,
                    minSize=(30, 30),
                    flags=cv2.CASCADE_SCALE_IMAGE
                )
            
            if len(faces) == 0:
                return {
                    'status': 'error',
                    'message': 'No face detected in the image. Please ensure your face is clearly visible.',
                    'face_count': 0
                }
            
            if len(faces) > 1:
                return {
                    'status': 'error',
                    'message': 'Multiple faces detected. Please ensure only one person is in the photo.',
                    'face_count': len(faces)
                }
            
            # Get the detected face
            x, y, w, h = faces[0]
            face_roi = gray[y:y+h, x:x+w]
            
            # Resize face for consistent processing
            face_resized = cv2.resize(face_roi, (100, 100))
            
            # Extract face embedding using LBPH features
            face_embedding = self._extract_face_embedding(face_resized)
            
            # Assess face quality
            quality_assessment = self._assess_face_quality(face_roi, image.shape)
            
            # Create face hash for storage
            face_hash = self._create_face_hash(face_embedding)
            
            return {
                'status': 'success',
                'face_detected': True,
                'face_count': 1,
                'face_coordinates': {
                    'x': to_json_serializable(x),
                    'y': to_json_serializable(y),
                    'width': to_json_serializable(w),
                    'height': to_json_serializable(h)
                },
                'face_embedding': face_embedding.tolist(),
                'face_hash': face_hash,
                'quality_assessment': quality_assessment,
                'embedding_size': len(face_embedding)
            }
            
        except Exception as e:
            logger.error(f"Face detection error: {str(e)}")
            return {
                'status': 'error',
                'message': f'Face detection failed: {str(e)}'
            }
    
    def _extract_face_embedding(self, face_image: np.ndarray) -> np.ndarray:
        """
        Extract face embedding using Local Binary Pattern Histogram (LBPH).
        
        Args:
            face_image: Grayscale face image (100x100)
            
        Returns:
            Face embedding vector
        """
        try:
            # Method 1: LBPH Histogram Features
            lbp_hist = self._compute_lbp_histogram(face_image)
            
            # Method 2: HOG Features (Histogram of Oriented Gradients)
            hog_features = self._compute_hog_features(face_image)
            
            # Method 3: Basic statistical features
            stat_features = self._compute_statistical_features(face_image)
            
            # Combine all features into a single embedding
            combined_embedding = np.concatenate([lbp_hist, hog_features, stat_features])
            
            # Normalize the embedding
            norm = np.linalg.norm(combined_embedding)
            if norm > 0:
                combined_embedding = combined_embedding / norm
            
            return combined_embedding
            
        except Exception as e:
            logger.error(f"Feature extraction error: {str(e)}")
            # Fallback: simple pixel intensity histogram
            hist = cv2.calcHist([face_image], [0], None, [256], [0, 256])
            return hist.flatten() / np.sum(hist)
    
    def _compute_lbp_histogram(self, image: np.ndarray) -> np.ndarray:
        """Compute Local Binary Pattern histogram."""
        try:
            # Simple LBP implementation
            lbp = np.zeros_like(image)
            for i in range(1, image.shape[0] - 1):
                for j in range(1, image.shape[1] - 1):
                    center = image[i, j]
                    binary_string = ""
                    # 8-connected neighbors
                    neighbors = [
                        image[i-1, j-1], image[i-1, j], image[i-1, j+1],
                        image[i, j+1], image[i+1, j+1], image[i+1, j],
                        image[i+1, j-1], image[i, j-1]
                    ]
                    for neighbor in neighbors:
                        binary_string += '1' if neighbor >= center else '0'
                    lbp[i, j] = int(binary_string, 2)
            
            # Compute histogram
            hist, _ = np.histogram(lbp.ravel(), bins=256, range=[0, 256])
            return hist.astype(np.float32)
            
        except Exception:
            # Fallback: simple intensity histogram
            hist, _ = np.histogram(image.ravel(), bins=32, range=[0, 256])
            return hist.astype(np.float32)
    
    def _compute_hog_features(self, image: np.ndarray) -> np.ndarray:
        """Compute simplified HOG features."""
        try:
            # Compute gradients
            grad_x = cv2.Sobel(image, cv2.CV_64F, 1, 0, ksize=3)
            grad_y = cv2.Sobel(image, cv2.CV_64F, 0, 1, ksize=3)
            
            # Compute magnitude and angle
            magnitude = np.sqrt(grad_x**2 + grad_y**2)
            angle = np.arctan2(grad_y, grad_x) * 180 / np.pi
            angle[angle < 0] += 180
            
            # Create histogram of oriented gradients (simplified)
            hist, _ = np.histogram(angle.ravel(), bins=18, range=[0, 180], weights=magnitude.ravel())
            return hist.astype(np.float32)
            
        except Exception:
            # Fallback: edge detection
            edges = cv2.Canny(image, 50, 150)
            hist, _ = np.histogram(edges.ravel(), bins=16, range=[0, 256])
            return hist.astype(np.float32)
    
    def _compute_statistical_features(self, image: np.ndarray) -> np.ndarray:
        """Compute basic statistical features of the face image."""
        try:
            features = []
            
            # Global statistics
            features.extend([
                np.mean(image),
                np.std(image),
                np.min(image),
                np.max(image),
                np.median(image)
            ])
            
            # Divide image into quadrants and compute statistics
            h, w = image.shape
            quadrants = [
                image[:h//2, :w//2],    # Top-left
                image[:h//2, w//2:],    # Top-right
                image[h//2:, :w//2],    # Bottom-left
                image[h//2:, w//2:]     # Bottom-right
            ]
            
            for quad in quadrants:
                features.extend([
                    np.mean(quad),
                    np.std(quad)
                ])
            
            return np.array(features, dtype=np.float32)
            
        except Exception:
            # Fallback: basic statistics
            return np.array([
                np.mean(image),
                np.std(image),
                np.min(image),
                np.max(image)
            ], dtype=np.float32)
    
    def compare_face_embeddings(self, embedding1: List[float], embedding2: List[float]) -> Dict[str, Any]:
        """
        Compare two face embeddings for similarity.
        
        Args:
            embedding1: First face embedding
            embedding2: Second face embedding
            
        Returns:
            Comparison results with similarity scores
        """
        try:
            emb1 = np.array(embedding1).reshape(1, -1)
            emb2 = np.array(embedding2).reshape(1, -1)
            
            # Ensure embeddings have the same length
            if emb1.shape[1] != emb2.shape[1]:
                min_len = min(emb1.shape[1], emb2.shape[1])
                emb1 = emb1[:, :min_len]
                emb2 = emb2[:, :min_len]
            
            # Compute cosine similarity manually
            dot_product = np.dot(emb1.flatten(), emb2.flatten())
            norm_a = np.linalg.norm(emb1.flatten())
            norm_b = np.linalg.norm(emb2.flatten())
            
            if norm_a == 0 or norm_b == 0:
                cosine_sim = 0.0
            else:
                cosine_sim = dot_product / (norm_a * norm_b)
            
            # Compute Euclidean distance
            euclidean_dist = np.linalg.norm(emb1 - emb2)
            
            # Determine if faces are similar
            is_similar = (
                cosine_sim >= self.similarity_threshold or
                euclidean_dist <= self.distance_threshold
            )
            
            return {
                'cosine_similarity': float(cosine_sim),
                'euclidean_distance': float(euclidean_dist),
                'is_similar': is_similar,
                'confidence_score': float(cosine_sim),
                'similarity_threshold': self.similarity_threshold,
                'distance_threshold': self.distance_threshold
            }
            
        except Exception as e:
            logger.error(f"Face comparison error: {str(e)}")
            return {
                'cosine_similarity': 0.0,
                'euclidean_distance': float('inf'),
                'is_similar': False,
                'confidence_score': 0.0,
                'error': str(e)
            }
    
    def check_for_duplicate_faces(self, new_embedding: List[float], existing_embeddings: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Check if a new face embedding matches any existing user faces.
        
        Args:
            new_embedding: Face embedding of new user
            existing_embeddings: List of existing user embeddings with metadata
            
        Returns:
            Duplicate detection results
        """
        try:
            if not existing_embeddings:
                return {
                    'duplicate_found': False,
                    'message': 'No existing users to compare against'
                }
            
            best_match = None
            highest_similarity = 0.0
            
            for user_data in existing_embeddings:
                if 'face_embedding' not in user_data:
                    continue
                
                comparison = self.compare_face_embeddings(
                    new_embedding, 
                    user_data['face_embedding']
                )
                
                if comparison['is_similar'] and comparison['confidence_score'] > highest_similarity:
                    highest_similarity = comparison['confidence_score']
                    best_match = {
                        'user_id': user_data.get('_id'),
                        'email': user_data.get('email'),
                        'national_id': user_data.get('national_id'),
                        'similarity_score': comparison['confidence_score'],
                        'comparison_details': comparison
                    }
            
            if best_match:
                return {
                    'duplicate_found': True,
                    'message': 'A user with a similar face is already registered',
                    'match_details': best_match,
                    'similarity_score': highest_similarity
                }
            else:
                return {
                    'duplicate_found': False,
                    'message': 'No duplicate face found',
                    'checked_users': len(existing_embeddings)
                }
                
        except Exception as e:
            logger.error(f"Duplicate check error: {str(e)}")
            return {
                'duplicate_found': False,
                'message': f'Error during duplicate check: {str(e)}',
                'error': str(e)
            }
    
    def _create_face_hash(self, embedding: np.ndarray) -> str:
        """Create a hash from face embedding for quick lookup."""
        try:
            # Create a simple hash from the embedding
            hash_input = (embedding * 1000).astype(np.int32)
            hash_value = hash(tuple(hash_input))
            return f"face_{abs(hash_value):016x}"
        except Exception:
            return f"face_{hash(str(embedding)):016x}"
    
    def _assess_face_quality(self, face_roi: np.ndarray, image_shape: Tuple[int, int, int]) -> Dict[str, Any]:
        """
        Assess the quality of the detected face.
        
        Args:
            face_roi: Face region of interest
            image_shape: Original image dimensions
            
        Returns:
            Quality assessment results
        """
        try:
            h, w = face_roi.shape
            image_h, image_w = image_shape[:2]
            
            # Face size relative to image
            face_area = h * w
            image_area = image_h * image_w
            face_ratio = face_area / image_area
            
            # Sharpness (Laplacian variance)
            variance = cv2.Laplacian(face_roi, cv2.CV_64F).var()
            
            # Quality score calculation
            size_score = min(100, (face_area / 2500) * 50)  # Good if face is at least 50x50
            sharpness_score = min(100, variance / 10)        # Good if variance > 100
            ratio_score = min(100, face_ratio * 1000)        # Good if face is significant portion
            
            quality_score = (size_score + sharpness_score + ratio_score) / 3
            
            # Quality level
            if quality_score >= 80:
                quality_level = "excellent"
            elif quality_score >= 60:
                quality_level = "good"
            elif quality_score >= 40:
                quality_level = "fair"
            else:
                quality_level = "poor"
            
            return {
                'quality_score': to_json_serializable(round(quality_score, 2)),
                'quality_level': quality_level,
                'face_size': {'width': to_json_serializable(w), 'height': to_json_serializable(h)},
                'face_area': to_json_serializable(face_area),
                'face_ratio': to_json_serializable(round(face_ratio, 4)),
                'sharpness': to_json_serializable(round(variance, 2)),
                'recommendations': self._get_quality_recommendations(quality_score, variance)
            }
            
        except Exception as e:
            logger.error(f"Quality assessment error: {str(e)}")
            return {
                'quality_score': 0,
                'quality_level': 'unknown',
                'error': str(e)
            }
    
    def _get_quality_recommendations(self, quality_score: float, sharpness: float) -> List[str]:
        """Get recommendations for improving photo quality."""
        recommendations = []
        
        if quality_score < 60:
            recommendations.append("Move closer to the camera for a larger face")
        if sharpness < 50:
            recommendations.append("Ensure good lighting and hold the camera steady")
        if quality_score < 40:
            recommendations.append("Face the camera directly and remove any obstructions")
        
        if not recommendations:
            recommendations.append("Photo quality is good for registration")
        
        return recommendations
    
    def _decode_image(self, image_data: str) -> bytes:
        """Decode base64 image data."""
        try:
            if image_data.startswith('data:image'):
                # Remove data:image/jpeg;base64, prefix
                image_data = image_data.split(',')[1]
            
            return base64.b64decode(image_data)
            
        except Exception as e:
            logger.error(f"Image decode error: {str(e)}")
            raise ValueError(f"Invalid image data: {str(e)}")


# Global service instance
face_recognition_service = FaceRecognitionService() 
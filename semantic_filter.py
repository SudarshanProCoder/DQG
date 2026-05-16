"""
Semantic similarity filtering module using Sentence Transformers
Filters out duplicate or overly similar questions from generated sets
"""

from typing import List, Dict, Tuple, Optional
import numpy as np

# Try to import sentence-transformers
try:
    from sentence_transformers import SentenceTransformer
    import torch
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    SentenceTransformer = None

# Global model instance (lazy loading)
_semantic_model = None
_model_name = 'all-MiniLM-L6-v2'  # Lightweight and fast model


class SemanticFilter:
    """Filter questions based on semantic similarity"""
    
    def __init__(self, model_name: str = None, similarity_threshold: float = 0.85):
        """
        Initialize semantic filter
        
        Args:
            model_name: Name of the sentence transformer model to use
            similarity_threshold: Threshold for similarity (0-1). Questions above this are considered duplicates
        """
        self.model_name = model_name or _model_name
        self.similarity_threshold = similarity_threshold
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """Lazy load the sentence transformer model"""
        global _semantic_model
        
        if not SENTENCE_TRANSFORMERS_AVAILABLE:
            print("[WARNING] sentence-transformers not available. Semantic filtering will be disabled.")
            return None
        
        if _semantic_model is None:
            try:
                print(f"[INFO] Loading sentence transformer model: {self.model_name}")
                _semantic_model = SentenceTransformer(self.model_name)
                print("[INFO] Sentence transformer model loaded successfully")
            except Exception as e:
                print(f"[WARNING] Failed to load sentence transformer model: {e}")
                print("[WARNING] Semantic filtering will be disabled.")
                return None
        
        self.model = _semantic_model
        return self.model
    
    def compute_similarity(self, text1: str, text2: str) -> float:
        """
        Compute semantic similarity between two texts
        
        Args:
            text1: First text
            text2: Second text
            
        Returns:
            Similarity score between 0 and 1 (1 = identical, 0 = completely different)
        """
        if not self.model or not text1 or not text2:
            return 0.0
        
        try:
            # Generate embeddings
            embeddings = self.model.encode([text1, text2], convert_to_numpy=True)
            
            # Compute cosine similarity
            similarity = np.dot(embeddings[0], embeddings[1]) / (
                np.linalg.norm(embeddings[0]) * np.linalg.norm(embeddings[1])
            )
            
            # Normalize to 0-1 range (cosine similarity is already -1 to 1, but typically 0 to 1 for text)
            similarity = max(0.0, min(1.0, (similarity + 1) / 2))
            
            return float(similarity)
        except Exception as e:
            print(f"[WARNING] Error computing similarity: {e}")
            return 0.0
    
    def compute_similarity_matrix(self, texts: List[str]) -> np.ndarray:
        """
        Compute similarity matrix for a list of texts
        
        Args:
            texts: List of text strings
            
        Returns:
            NxN numpy array of similarity scores
        """
        if not self.model or not texts:
            return np.zeros((len(texts), len(texts)))
        
        try:
            # Generate embeddings for all texts
            embeddings = self.model.encode(texts, convert_to_numpy=True)
            
            # Normalize embeddings
            norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
            norms[norms == 0] = 1  # Avoid division by zero
            embeddings_normalized = embeddings / norms
            
            # Compute cosine similarity matrix
            similarity_matrix = np.dot(embeddings_normalized, embeddings_normalized.T)
            
            # Normalize to 0-1 range
            similarity_matrix = (similarity_matrix + 1) / 2
            similarity_matrix = np.clip(similarity_matrix, 0.0, 1.0)
            
            return similarity_matrix
        except Exception as e:
            print(f"[WARNING] Error computing similarity matrix: {e}")
            return np.zeros((len(texts), len(texts)))
    
    def filter_similar_questions(self, questions: List[Dict], 
                                 reference_questions: Optional[List[Dict]] = None) -> Tuple[List[Dict], List[Dict]]:
        """
        Filter out questions that are too similar to each other or to reference questions
        
        Args:
            questions: List of question dictionaries to filter
            reference_questions: Optional list of reference questions to compare against
            
        Returns:
            Tuple of (filtered_questions, removed_questions)
        """
        if not self.model:
            # If model not available, return all questions
            return questions, []
        
        if not questions:
            return [], []
        
        # Extract question texts
        question_texts = [q.get('question_text', '') for q in questions]
        
        # Combine with reference questions if provided
        all_texts = question_texts.copy()
        reference_texts = []
        if reference_questions:
            reference_texts = [q.get('question_text', '') for q in reference_questions]
            all_texts = reference_texts + question_texts
        
        if not all_texts:
            return questions, []
        
        try:
            # Compute similarity matrix
            similarity_matrix = self.compute_similarity_matrix(all_texts)
            
            # Find similar questions
            filtered_questions = []
            removed_questions = []
            num_reference = len(reference_texts)
            
            for i, question in enumerate(questions):
                question_idx = num_reference + i
                is_similar = False
                
                # Check similarity with reference questions
                if reference_texts:
                    for ref_idx in range(num_reference):
                        similarity = similarity_matrix[ref_idx, question_idx]
                        if similarity >= self.similarity_threshold:
                            is_similar = True
                            break
                
                # Check similarity with other questions in the same batch (only check previous ones)
                if not is_similar:
                    for prev_idx in range(num_reference, question_idx):
                        similarity = similarity_matrix[prev_idx, question_idx]
                        if similarity >= self.similarity_threshold:
                            is_similar = True
                            break
                
                if is_similar:
                    removed_questions.append(question)
                else:
                    filtered_questions.append(question)
            
            return filtered_questions, removed_questions
            
        except Exception as e:
            print(f"[WARNING] Error filtering questions: {e}")
            # On error, return all questions
            return questions, []
    
    def find_most_similar(self, query_text: str, candidate_texts: List[str], top_k: int = 5) -> List[Tuple[str, float]]:
        """
        Find the most similar texts to a query text
        
        Args:
            query_text: Query text to find similar texts for
            candidate_texts: List of candidate texts
            top_k: Number of top similar texts to return
            
        Returns:
            List of tuples (text, similarity_score) sorted by similarity (descending)
        """
        if not self.model or not query_text or not candidate_texts:
            return []
        
        try:
            # Compute similarities
            similarities = []
            query_embedding = self.model.encode([query_text], convert_to_numpy=True)[0]
            query_norm = np.linalg.norm(query_embedding)
            
            for candidate in candidate_texts:
                candidate_embedding = self.model.encode([candidate], convert_to_numpy=True)[0]
                candidate_norm = np.linalg.norm(candidate_embedding)
                
                similarity = np.dot(query_embedding, candidate_embedding) / (query_norm * candidate_norm)
                similarity = max(0.0, min(1.0, (similarity + 1) / 2))
                similarities.append((candidate, float(similarity)))
            
            # Sort by similarity and return top_k
            similarities.sort(key=lambda x: x[1], reverse=True)
            return similarities[:top_k]
            
        except Exception as e:
            print(f"[WARNING] Error finding similar texts: {e}")
            return []


def create_semantic_filter(similarity_threshold: float = 0.85, model_name: str = None) -> Optional[SemanticFilter]:
    """
    Factory function to create a SemanticFilter instance
    
    Args:
        similarity_threshold: Threshold for similarity (0-1)
        model_name: Optional model name to use
        
    Returns:
        SemanticFilter instance or None if not available
    """
    if not SENTENCE_TRANSFORMERS_AVAILABLE:
        return None
    
    try:
        return SemanticFilter(model_name=model_name, similarity_threshold=similarity_threshold)
    except Exception as e:
        print(f"[WARNING] Failed to create semantic filter: {e}")
        return None


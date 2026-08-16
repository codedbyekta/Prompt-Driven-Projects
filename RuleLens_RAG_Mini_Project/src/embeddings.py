import os
import logging
from typing import List
from google import genai
from google.genai import types

logger = logging.getLogger("RuleLens.Embeddings")


class GeminiEmbedder:
    """
    Handles generation of vector embeddings for document chunks and user queries
    using Google GenAI Python SDK (google-genai).
    """

    def __init__(self, api_key: str = None, model_name: str = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError(
                "GEMINI_API_KEY is missing. Please set it in your .env file."
            )

        self.client = genai.Client(api_key=self.api_key)

        # Default embedding model: gemini-embedding-001
        self.model_name = model_name or os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001")

    def embed_text(self, text: str) -> List[float]:
        """
        Generates an embedding vector for a single string query.
        """
        if not text or not text.strip():
            raise ValueError("Text to embed cannot be empty.")

        response = self.client.models.embed_content(
            model=self.model_name,
            contents=text.strip()
        )

        if not response.embeddings or not response.embeddings[0].values:
            raise RuntimeError(f"Failed to generate embedding for text using model {self.model_name}")

        return list(response.embeddings[0].values)

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """
        Generates embedding vectors for a list of document chunk texts.
        Generates an individual embedding vector for each chunk.
        """
        if not texts:
            return []

        embeddings = []
        for text in texts:
            if not text or not text.strip():
                continue
            response = self.client.models.embed_content(
                model=self.model_name,
                contents=text.strip()
            )
            if response.embeddings and response.embeddings[0].values:
                embeddings.append(list(response.embeddings[0].values))
            else:
                logger.warning(f"Empty embedding returned for text chunk: {text[:30]}...")

        return embeddings

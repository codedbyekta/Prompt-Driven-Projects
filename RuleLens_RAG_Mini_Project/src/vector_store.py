import os
import logging
from typing import List, Dict, Any, Tuple
import chromadb
from chromadb.config import Settings

logger = logging.getLogger("RuleLens.VectorStore")


class RuleLensVectorStore:
    """
    Manages ChromaDB persistent vector collection for storing document chunk embeddings
    and performing similarity searches.
    """

    def __init__(self, db_dir: str = "./chroma_db", collection_name: str = "rulelens_chunks"):
        self.db_dir = db_dir
        self.collection_name = collection_name
        os.makedirs(self.db_dir, exist_ok=True)

        self.client = chromadb.PersistentClient(path=self.db_dir)
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"}
        )

    def add_chunks(self, chunks: List[Dict[str, Any]], embeddings: List[List[float]]) -> int:
        """
        Adds document chunks and their corresponding embedding vectors into ChromaDB.
        """
        if not chunks or not embeddings:
            return 0

        ids = [c["chunk_id"] for c in chunks]
        documents = [c["text"] for c in chunks]
        metadatas = [
            {
                "document_name": c["document_name"],
                "page_number": c["page_number"],
                "char_count": c.get("char_count", len(c["text"]))
            }
            for c in chunks
        ]

        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas
        )

        return len(chunks)

    def query_similar_chunks(
        self, query_embedding: List[float], top_k: int = 4
    ) -> List[Dict[str, Any]]:
        """
        Queries ChromaDB for top_k most relevant chunks using cosine similarity.
        Returns list of dictionary objects with text, metadata, and distance.
        """
        if self.collection.count() == 0:
            return []

        # Chroma query
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, self.collection.count()),
            include=["documents", "metadatas", "distances"]
        )

        retrieved_chunks = []
        if results and results.get("documents") and results["documents"][0]:
            docs = results["documents"][0]
            metas = results["metadatas"][0]
            ids = results["ids"][0]
            distances = results["distances"][0] if "distances" in results else [0.0] * len(docs)

            for i in range(len(docs)):
                retrieved_chunks.append({
                    "chunk_id": ids[i],
                    "text": docs[i],
                    "document_name": metas[i].get("document_name", "Unknown"),
                    "page_number": metas[i].get("page_number", 1),
                    "distance": float(distances[i]),
                    # Convert cosine distance to similarity score (1 - distance)
                    "similarity_score": round(max(0.0, 1.0 - float(distances[i])), 4)
                })

        return retrieved_chunks

    def clear_collection(self):
        """
        Deletes and recreates the ChromaDB collection.
        """
        try:
            self.client.delete_collection(name=self.collection_name)
        except Exception as e:
            logger.info(f"Collection deletion info: {e}")

        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"}
        )

    def get_stats(self) -> Dict[str, Any]:
        """
        Returns stats about stored documents and chunk counts.
        """
        total_chunks = self.collection.count()
        doc_names = set()
        if total_chunks > 0:
            all_meta = self.collection.get(include=["metadatas"])
            if all_meta and all_meta.get("metadatas"):
                for m in all_meta["metadatas"]:
                    if m and "document_name" in m:
                        doc_names.add(m["document_name"])

        return {
            "total_chunks": total_chunks,
            "document_count": len(doc_names),
            "document_names": sorted(list(doc_names))
        }

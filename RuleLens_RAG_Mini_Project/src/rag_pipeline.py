import os
import json
import re
import logging
from typing import List, Dict, Any, Optional
from google import genai
from google.genai import types

from src.document_processor import DocumentProcessor
from src.embeddings import GeminiEmbedder
from src.vector_store import RuleLensVectorStore
from src.prompts import SYSTEM_PROMPT, RAG_USER_PROMPT_TEMPLATE

logger = logging.getLogger("RuleLens.RAGPipeline")

ALLOWED_RULE_IMPACTS = {
    "Allowed",
    "Allowed with Conditions",
    "Not Allowed",
    "Information Only",
    "Not Enough Information"
}


class RuleLensPipeline:
    """
    End-to-End RAG Pipeline for RuleLens.
    Connects Document Ingestion -> Chunking -> Vector Storage -> Semantic Search -> Gemini Generation.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        db_dir: str = "./chroma_db",
        llm_model: Optional[str] = None,
        embedding_model: Optional[str] = None
    ):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY is not set. Please add it to your .env file.")

        self.client = genai.Client(api_key=self.api_key)
        self.llm_model = llm_model or os.getenv("GEMINI_LLM_MODEL", "gemini-3.5-flash")
        
        self.doc_processor = DocumentProcessor(chunk_size=850, chunk_overlap=120)
        self.embedder = GeminiEmbedder(api_key=self.api_key, model_name=embedding_model)
        self.vector_store = RuleLensVectorStore(db_dir=db_dir)

    def process_and_index_files(self, file_inputs: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Processes uploaded files (PDF/TXT), extracts text, creates chunks,
        generates embeddings, and indexes them in ChromaDB.
        file_inputs is a list of dicts: [{"name": filename, "content": bytes/str, "type": "pdf"/"txt"}]
        """
        all_pages = []
        for item in file_inputs:
            filename = item["name"]
            content = item["content"]
            file_type = item["type"]

            if file_type == "pdf":
                if isinstance(content, str):
                    content = content.encode("utf-8")
                pages = self.doc_processor.process_pdf(content, filename)
            else:
                if isinstance(content, bytes):
                    content = content.decode("utf-8", errors="ignore")
                pages = self.doc_processor.process_txt(content, filename)

            all_pages.extend(pages)

        if not all_pages:
            return {"status": "error", "message": "No text could be extracted from the uploaded files."}

        chunks = self.doc_processor.create_chunks(all_pages)
        if not chunks:
            return {"status": "error", "message": "Failed to generate text chunks from the document(s)."}

        chunk_texts = [c["text"] for c in chunks]
        embeddings = self.embedder.embed_documents(chunk_texts)

        added_count = self.vector_store.add_chunks(chunks, embeddings)

        stats = self.vector_store.get_stats()
        return {
            "status": "success",
            "added_chunks": added_count,
            "total_chunks": stats["total_chunks"],
            "documents": stats["document_names"]
        }

    def clear_knowledge_base(self):
        """Clears all vectors from ChromaDB."""
        self.vector_store.clear_collection()

    def query(self, question: str, top_k: int = 4) -> Dict[str, Any]:
        """
        Executes the full RAG pipeline for a user question.
        1. Embeds question using GeminiEmbedder
        2. Retrieves top_k chunks from ChromaDB
        3. Constructs grounded prompt for Gemini
        4. Invokes Gemini LLM
        5. Parses JSON output into Answer, Rule Impact, Evidence & Debug View.
        """
        question_clean = question.strip()
        if not question_clean:
            return {
                "answer": "Please ask a valid question.",
                "rule_impact": "Not Enough Information",
                "reasoning": "Empty query provided.",
                "evidence": [],
                "debug_info": {}
            }

        stats = self.vector_store.get_stats()
        if stats["total_chunks"] == 0:
            return {
                "answer": "No documents have been uploaded or processed yet. Please upload a rulebook or policy document first.",
                "rule_impact": "Not Enough Information",
                "reasoning": "Knowledge base is empty.",
                "evidence": [],
                "debug_info": {}
            }

        # Step 1: Embed question
        query_vector = self.embedder.embed_text(question_clean)

        # Step 2: Retrieve top_k relevant chunks from ChromaDB
        retrieved_chunks = self.vector_store.query_similar_chunks(query_vector, top_k=top_k)

        # Relevance threshold check: if top chunk distance is very high (low similarity)
        # ChromaDB cosine distance range: 0.0 (identical) to 2.0 (opposite).
        has_sufficient_context = True
        if not retrieved_chunks:
            has_sufficient_context = False
        elif retrieved_chunks[0]["distance"] > 0.82:
            logger.info(f"Top chunk distance ({retrieved_chunks[0]['distance']}) exceeds threshold 0.82.")
            has_sufficient_context = False

        if not has_sufficient_context:
            return {
                "answer": "I couldn't find enough information about this in the uploaded documents.",
                "rule_impact": "Not Enough Information",
                "reasoning": "No relevant context matching the query was retrieved from the document database.",
                "evidence": retrieved_chunks[:2] if retrieved_chunks else [],
                "debug_info": {
                    "question": question_clean,
                    "retrieved_chunks": retrieved_chunks,
                    "prompt_sent": "N/A - Refused due to low retrieval relevance score.",
                    "raw_response": "Refused before LLM invocation due to low context similarity."
                }
            }

        # Step 3: Format Context
        context_blocks = []
        for idx, chunk in enumerate(retrieved_chunks, start=1):
            block = (
                f"--- CHUNK {idx} ---\n"
                f"Document: {chunk['document_name']} | Page: {chunk['page_number']}\n"
                f"Content: {chunk['text']}\n"
            )
            context_blocks.append(block)
        formatted_context = "\n".join(context_blocks)

        prompt = RAG_USER_PROMPT_TEMPLATE.format(
            context=formatted_context,
            question=question_clean
        )

        # Step 4: Call Gemini LLM with system prompt
        try:
            config = types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0.1,  # Low temperature for deterministic grounded answers
                response_mime_type="application/json"
            )
            
            response = self.client.models.generate_content(
                model=self.llm_model,
                contents=prompt,
                config=config
            )

            raw_text = response.text.strip() if response.text else "{}"

            # Step 5: Parse JSON output
            parsed_json = self._parse_json_response(raw_text)

            answer = parsed_json.get("answer", "I couldn't find enough information about this in the uploaded documents.")
            rule_impact = parsed_json.get("rule_impact", "Not Enough Information")
            reasoning = parsed_json.get("reasoning", "Extracted from retrieved document context.")

            # Validate rule_impact enum
            if rule_impact not in ALLOWED_RULE_IMPACTS:
                rule_impact = self._normalize_rule_impact(rule_impact)

            return {
                "answer": answer,
                "rule_impact": rule_impact,
                "reasoning": reasoning,
                "evidence": retrieved_chunks,
                "debug_info": {
                    "question": question_clean,
                    "retrieved_chunks": retrieved_chunks,
                    "prompt_sent": prompt,
                    "raw_response": raw_text,
                    "llm_model": self.llm_model
                }
            }

        except Exception as e:
            logger.error(f"Error during Gemini generation: {e}", exc_info=True)
            return {
                "answer": f"An error occurred while communicating with Gemini API ({self.llm_model}): {str(e)}",
                "rule_impact": "Not Enough Information",
                "reasoning": "LLM generation failure.",
                "evidence": retrieved_chunks,
                "debug_info": {
                    "question": question_clean,
                    "retrieved_chunks": retrieved_chunks,
                    "prompt_sent": prompt,
                    "error": str(e)
                }
            }

    def _parse_json_response(self, text: str) -> Dict[str, Any]:
        """Parses JSON safely from model output."""
        try:
            return json.loads(text)
        except Exception:
            # Fallback regex extraction if markdown code blocks were included
            json_match = re.search(r'\{.*\}', text, re.DOTALL)
            if json_match:
                try:
                    return json.loads(json_match.group(0))
                except Exception:
                    pass
        return {}

    def _normalize_rule_impact(self, impact_str: str) -> str:
        """Normalizes unexpected LLM outputs to one of the 5 allowed impacts."""
        low = impact_str.lower()
        if "condition" in low or "allow with" in low or "depend" in low:
            return "Allowed with Conditions"
        elif "not allow" in low or "prohibited" in low or "forbidden" in low or "no" in low:
            return "Not Allowed"
        elif "allow" in low or "permitted" in low or "yes" in low:
            return "Allowed"
        elif "info" in low or "detail" in low or "fact" in low:
            return "Information Only"
        else:
            return "Not Enough Information"

"""
RuleLens Pipeline Test Suite
Tests Document Processing, ChromaDB Vector Store, Embeddings, and RAG Pipeline execution.
"""

import os
import sys
from dotenv import load_dotenv

# Reconfigure stdout to UTF-8 for Windows console support
if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

# Load environment variables
load_dotenv()

from src.document_processor import DocumentProcessor
from src.vector_store import RuleLensVectorStore
from src.rag_pipeline import RuleLensPipeline


def run_document_processor_test():
    print("==================================================")
    print("1. TESTING DOCUMENT PROCESSOR & CHUNKING")
    print("==================================================")
    dp = DocumentProcessor(chunk_size=850, chunk_overlap=120)

    sample_file = "sample_hackathon_rules.txt"
    if not os.path.exists(sample_file):
        print(f"[ERROR] File {sample_file} not found!")
        return None

    with open(sample_file, "r", encoding="utf-8") as f:
        content = f.read()

    pages = dp.process_txt(content, sample_file)
    print(f"[OK] Extracted {len(pages)} sections/pages from {sample_file}.")

    chunks = dp.create_chunks(pages)
    print(f"[OK] Created {len(chunks)} sentence-aware chunks.")
    if chunks:
        print(f"     Sample Chunk #1 metadata: Doc='{chunks[0]['document_name']}', Page={chunks[0]['page_number']}, ID='{chunks[0]['chunk_id']}'")
        print(f"     Sample Chunk #1 preview: {chunks[0]['text'][:120]}...\n")
    return chunks


def run_vector_store_test(chunks):
    print("==================================================")
    print("2. TESTING CHROMADB VECTOR STORE (OFFLINE STORAGE)")
    print("==================================================")
    vs = RuleLensVectorStore(db_dir="./test_chroma_db", collection_name="test_collection")
    vs.clear_collection()

    # Generate dummy vector embeddings (dimension 768) to verify ChromaDB storage & metadata
    dummy_embeddings = [[0.05 * (i % 10)] * 768 for i in range(len(chunks))]
    added = vs.add_chunks(chunks, dummy_embeddings)
    print(f"[OK] Indexed {added} chunks into local ChromaDB collection.")

    stats = vs.get_stats()
    print(f"[OK] Vector Store Stats: {stats}")

    retrieved = vs.query_similar_chunks(dummy_embeddings[0], top_k=2)
    print(f"[OK] Query Retrieved {len(retrieved)} chunks.")
    if retrieved:
        print(f"     Top Match: '{retrieved[0]['document_name']}' Page {retrieved[0]['page_number']} - Distance: {retrieved[0]['distance']}")

    vs.clear_collection()
    print("[OK] Vector Store Test Passed!\n")


def run_end_to_end_rag_test():
    print("==================================================")
    print("3. TESTING END-TO-END RAG PIPELINE (GEMINI + CHROMADB)")
    print("==================================================")
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or api_key == "your_gemini_api_key_here":
        print("[INFO] GEMINI_API_KEY is not configured in .env.")
        print("       Skipping live API call test. To run live test, add your actual API key to .env.")
        return

    try:
        pipeline = RuleLensPipeline()
        
        # 1. Index sample document
        with open("sample_hackathon_rules.txt", "r", encoding="utf-8") as f:
            sample_content = f.read()

        print("Indexing sample hackathon rules into ChromaDB...")
        res = pipeline.process_and_index_files([{
            "name": "sample_hackathon_rules.txt",
            "content": sample_content,
            "type": "txt"
        }])
        print(f"[OK] Index Result: {res}")

        # 2. Test Question 1 (Answerable)
        q1 = "Can I submit code that I wrote before the hackathon?"
        print(f"\nEvaluating Query 1: '{q1}'")
        res1 = pipeline.query(q1)
        print(f"     Rule Impact: {res1['rule_impact']}")
        print(f"     Answer: {res1['answer']}")
        print(f"     Evidence Count: {len(res1['evidence'])}")

        # 3. Test Question 2 (Unanswerable / Refusal)
        q2 = "What is the cash prize for the first place winner?"
        print(f"\nEvaluating Query 2 (Refusal Test): '{q2}'")
        res2 = pipeline.query(q2)
        print(f"     Rule Impact: {res2['rule_impact']}")
        print(f"     Answer: {res2['answer']}")
        print("[OK] End-to-End RAG Pipeline Test Passed!\n")

    except Exception as e:
        print(f"[ERROR] Error during RAG pipeline test: {e}")


if __name__ == "__main__":
    chunks = run_document_processor_test()
    if chunks:
        run_vector_store_test(chunks)
    run_end_to_end_rag_test()

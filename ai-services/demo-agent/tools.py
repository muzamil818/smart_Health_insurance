
import importlib.util
from pathlib import Path

# Locate the existing RAG file
ROOT = Path(__file__).resolve().parent.parent
RAG_FILE = ROOT / "app" / "rag-pipline.py"

# Import existing RAG without changing it
spec = importlib.util.spec_from_file_location(
    "rag_module", RAG_FILE
)

rag = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rag)


def search_policy(question):
    """Retrieve relevant policy information."""
    results = rag.retrieve(question)

    relevant_chunks = [
        item["text"]
        for item in results
      if item["similarity"] >= 0.15
    ]

    return relevant_chunks


def get_policy_answer(question):
    """Get an answer using the existing RAG system."""
    return rag.answer_question(question)

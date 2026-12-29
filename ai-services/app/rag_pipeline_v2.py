import os
import re
import json
from pathlib import Path

from dotenv import load_dotenv
from google import genai
import faiss
from sentence_transformers import SentenceTransformer

try:
    from qwen_client import ask_qwen          # when run as: python app/rag_pipeline_v2.py
except ImportError:
    from app.qwen_client import ask_qwen

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("GEMINI_API_KEY is missing. Check your .env file.")
gemini = genai.Client(api_key=api_key)

POLICY_DIR = ROOT / "data" / "policies"
INDEX_DIR = ROOT / "storage" / "faiss_index_v2"      # separate from your old index
INDEX_FILE = INDEX_DIR / "index.faiss"
CHUNKS_FILE = INDEX_DIR / "chunks.json"
EMBED_NAME = "sentence-transformers/all-MiniLM-L6-v2"

TOP_K = 3
# Chunks scoring below this are dropped. Calibrate it using the printed scores.
MIN_SIMILARITY = float(os.getenv("MIN_SIMILARITY", "0.15"))

embedder = SentenceTransformer(EMBED_NAME)           # loaded once, not on every question
_index = None
_records = None


def split_words(text, size=100, overlap=20):
    words = text.split()
    return [" ".join(words[i:i + size])
            for i in range(0, len(words), size - overlap)
            if words[i:i + size]]


def split_sections(text):
    """One chunk per '## Heading' section, so each chunk holds one rule."""
    parts = [p.strip() for p in re.split(r"(?m)^(?=## )", text) if p.strip()]
    sections = [p for p in parts if p.startswith("## ")]
    return sections if sections else split_words(text)

def build_index():
    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    records = []
    for file in POLICY_DIR.glob("*.txt"):
        text = file.read_text(encoding="utf-8")
        for number, chunk in enumerate(split_sections(text)):
            records.append({"text": chunk, "source": file.name, "chunk": number})
    if not records:
        raise ValueError(f"No .txt policy files found in {POLICY_DIR}")

    vectors = embedder.encode(
        [r["text"] for r in records],
        normalize_embeddings=True, convert_to_numpy=True,
    ).astype("float32")
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)

    faiss.write_index(index, str(INDEX_FILE))
    CHUNKS_FILE.write_text(json.dumps(records, indent=2), encoding="utf-8")
    print(f"Indexed {len(records)} chunks.")


def retrieve(question, top_k=TOP_K):
    global _index, _records
    if _index is None:
        _index = faiss.read_index(str(INDEX_FILE))
        _records = json.loads(CHUNKS_FILE.read_text(encoding="utf-8"))
    q = embedder.encode([question], normalize_embeddings=True,
                        convert_to_numpy=True).astype("float32")
    scores, positions = _index.search(q, min(top_k, len(_records)))
    results = []
    for score, pos in zip(scores[0], positions[0]):
        if pos >= 0:
            item = _records[int(pos)].copy()
            item["similarity"] = float(score)
            results.append(item)
    return results


def ask_gemini(question, chunks):
    context = "\n\n".join(chunks)
    prompt = f"""
You are a helpful assistant for a health insurance
claim processing system.

Answer the question using only the policy context below.

Rules:
- Do not invent policy terms or coverage amounts.
- If the context does not contain the answer, say so.
- Do not declare a claim fraudulent based only on missing
  documents or unusual patterns.
- Explain which policy information supports your answer.

Policy context:
{context}

Question:
{question}

Answer:
"""
    response = gemini.models.generate_content(
        model="gemini-3.5-flash-lite", contents=prompt)
    return response.text or "No answer was generated."


def answer_question(question):
    retrieved = retrieve(question)

    print("\n--- Retrieved chunks ---")
    for i, item in enumerate(retrieved, 1):
        keep = "kept" if item["similarity"] >= MIN_SIMILARITY else "DROPPED"
        print(f"[{i}] similarity={item['similarity']:.3f} ({keep}) "
              f"{item['text'][:90]}...")

    chunks = [r["text"] for r in retrieved if r["similarity"] >= MIN_SIMILARITY]

    try:
        return ask_qwen(question, chunks), "Qwen (fine-tuned)"
    except Exception as error:
        print(f"[Qwen unavailable: {error}] -> falling back to Gemini")
        if not chunks:
            return ("I could not find relevant information in the policy.",
                    "no chunks, Gemini skipped")
        return ask_gemini(question, chunks), "Gemini (fallback)"


if __name__ == "__main__":
    print("Building the policy index...")
    build_index()

    print("\n=== Health Insurance RAG Assistant (Qwen + Gemini fallback) ===")
    print("Type 'exit' to quit.\n")

    while True:
        question = input("You: ").strip()
        if question.lower() in ("exit", "quit"):
            print("Goodbye!")
            break
        if not question:
            continue
        try:
            answer, who = answer_question(question)
            print(f"\nAssistant [{who}]: {answer}\n")
        except Exception as error:
            print(f"\nError: {error}\n")
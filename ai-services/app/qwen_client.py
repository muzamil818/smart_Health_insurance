import os
import requests

# Paste your current Colab URL here, or set it as an environment variable QWEN_URL
QWEN_URL = os.getenv("QWEN_URL", "https://smoking-investigations-floating-por.trycloudflare.com")

def ask_qwen(question: str, chunks: list[str], timeout: int = 60) -> str:
    r = requests.post(
        f"{QWEN_URL}/generate",
        json={"question": question, "chunks": chunks},
        timeout=timeout,
    )
    r.raise_for_status()
    return r.json()["answer"]
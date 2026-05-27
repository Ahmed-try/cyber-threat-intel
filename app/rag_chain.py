from typing import Tuple, List
from langchain_core.documents import Document
from app.vectorstore import get_retriever
from app.gemini_client import ask_gemini, get_active_model_name

def extract_severity(text: str) -> str:
    for level in ["CRITICAL", "HIGH", "MEDIUM", "LOW"]:
        if level in text.upper():
            return level
    return "UNKNOWN"

def build_prompt(question: str, chunks: List[Document]) -> str:
    context_parts = []
    for i, doc in enumerate(chunks, 1):
        source = doc.metadata.get("source", "unknown")
        cve_id = doc.metadata.get("cve_id", "")
        label = f"{cve_id} — {source}" if cve_id and cve_id != "Unknown" else source
        context_parts.append(f"[Source {i}: {label}]\n{doc.page_content}")

    context = "\n\n---\n\n".join(context_parts)

    return f"""You are an expert cybersecurity threat intelligence analyst.
Answer the question below using ONLY the provided context documents.
If the context does not have enough information, say so clearly.
Do NOT make up CVE IDs, scores, or facts.

CONTEXT DOCUMENTS:
{context}

QUESTION: {question}

Provide your answer in this exact structure:

## 🚨 Danger Assessment
[CRITICAL / HIGH / MEDIUM / LOW — with 2 sentence justification citing sources]

## 📋 What Is This Threat?
[Plain-English explanation]

## 💥 Attack Capabilities
[Bullet list of what an attacker can do]

## 🛡️ Mitigation Steps
[Numbered list of concrete actions, in priority order]

## ⏱️ Urgency
[Act immediately / Within 24 hours / Within a week / Monitor]

## 📚 Sources Referenced
[List the Source labels you used]
"""

def ask(question: str, top_k: int = 5) -> Tuple[str, List[Document]]:
    retriever = get_retriever(top_k=top_k)
    chunks = retriever.invoke(question)

    if not chunks:
        return (
            "⚠️ No relevant documents found. Please add files to /data and run ingestion.",
            []
        )

    prompt = build_prompt(question, chunks)
    answer = ask_gemini(prompt)
    return answer, chunks
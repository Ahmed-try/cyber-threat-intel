import os
import json
from typing import List
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from app.vectorstore import get_vectorstore

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")

def load_pdf(filepath: str) -> List[Document]:
    loader = PyPDFLoader(filepath)
    return loader.load()

def load_text(filepath: str) -> List[Document]:
    loader = TextLoader(filepath, encoding="utf-8")
    return loader.load()

def load_json_cve(filepath: str) -> List[Document]:
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    cves = []
    if isinstance(data, list):
        cves = data
    elif "vulnerabilities" in data:
        cves = [v.get("cve", {}) for v in data.get("vulnerabilities", [])]
    else:
        cves = [data]

    documents = []
    for cve in cves:
        if not cve:
            continue
        descs = cve.get("descriptions", [])
        description = next(
            (d["value"] for d in descs if d.get("lang") == "en"),
            "No description"
        )
        metrics = cve.get("metrics", {})
        score, severity = "Unknown", "Unknown"
        if "cvssMetricV31" in metrics:
            c = metrics["cvssMetricV31"][0]["cvssData"]
            score = c.get("baseScore", "Unknown")
            severity = c.get("baseSeverity", "Unknown")
        elif "cvssMetricV2" in metrics:
            c = metrics["cvssMetricV2"][0]["cvssData"]
            score = c.get("baseScore", "Unknown")
            severity = "MEDIUM"

        text = f"""CVE ID: {cve.get('id', 'Unknown')}
Published: {cve.get('published', 'Unknown')}
Severity: {severity}
CVSS Score: {score}
Description: {description}
References: {', '.join([r.get('url','') for r in cve.get('references', [])[:3]])}"""

        documents.append(Document(
            page_content=text,
            metadata={
                "source": os.path.basename(filepath),
                "cve_id": cve.get("id", "Unknown"),
                "severity": severity,
                "cvss_score": str(score),
                "type": "cve"
            }
        ))
    return documents

def chunk_documents(documents: List[Document]) -> List[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=100,
        separators=["\n\n", "\n", ". ", " ", ""]
    )
    return splitter.split_documents(documents)

def ingest_file(filepath: str) -> int:
    ext = os.path.splitext(filepath)[1].lower()
    print(f"  Loading {os.path.basename(filepath)}...")

    if ext == ".pdf":
        raw_docs = load_pdf(filepath)
    elif ext in (".txt", ".md"):
        raw_docs = load_text(filepath)
    elif ext == ".json":
        raw_docs = load_json_cve(filepath)
    else:
        print(f"  Skipping unsupported type: {ext}")
        return 0

    chunks = chunk_documents(raw_docs)
    print(f"  Created {len(chunks)} chunks")

    vectorstore = get_vectorstore()
    vectorstore.add_documents(chunks)
    print(f"  Saved to ChromaDB ✅")
    return len(chunks)

def ingest_all() -> int:
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)
        print(f"Created data directory: {DATA_DIR}")
        return 0

    total = 0
    files = [f for f in os.listdir(DATA_DIR) if os.path.isfile(os.path.join(DATA_DIR, f))]
    print(f"\nFound {len(files)} files in /data\n")

    for filename in files:
        filepath = os.path.join(DATA_DIR, filename)
        total += ingest_file(filepath)

    print(f"\n✅ Done! Total chunks: {total}")
    return total
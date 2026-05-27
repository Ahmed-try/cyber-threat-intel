import sys
import os

# This adds the root project folder to Python's search path
# so it can find the 'app' package
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

# Now we can import from app/
from app.ingest import ingest_file, chunk_documents

DATA_DIR = os.path.join(ROOT, "data")

def ingest_all():
    print("=" * 50)
    print("  Cyber Threat Intel — Ingestion Script")
    print("=" * 50)
    print(f"\nLooking for files in: {DATA_DIR}\n")

    if not os.path.exists(DATA_DIR):
        print(f"ERROR: data folder not found at {DATA_DIR}")
        return 0

    files = [f for f in os.listdir(DATA_DIR)
             if os.path.isfile(os.path.join(DATA_DIR, f))]

    if not files:
        print("ERROR: No files found in /data folder!")
        print("Drop your PDFs/JSONs into the data\\ folder first.")
        return 0

    print(f"Found {len(files)} file(s):\n")
    total = 0

    for filename in files:
        filepath = os.path.join(DATA_DIR, filename)
        print(f"  Processing: {filename}")
        try:
            count = ingest_file(filepath)
            total += count
            print(f"  ✅ Done — {count} chunks created\n")
        except Exception as e:
            print(f"  ❌ Failed: {e}\n")

    print("=" * 50)
    print(f"  COMPLETE — {total} total chunks in ChromaDB")
    print("=" * 50)
    return total

if __name__ == "__main__":
    ingest_all()
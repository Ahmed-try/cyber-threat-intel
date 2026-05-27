from sentence_transformers import SentenceTransformer
from langchain_core.embeddings import Embeddings
from typing import List

_model = SentenceTransformer("all-MiniLM-L6-v2")

class MiniLMEmbeddings(Embeddings):
    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return _model.encode(texts, show_progress_bar=False).tolist()

    def embed_query(self, text: str) -> List[float]:
        return _model.encode([text], show_progress_bar=False)[0].tolist()

embeddings = MiniLMEmbeddings()
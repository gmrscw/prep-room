"""Lightweight FAISS index over resume text chunks (TF-IDF vectors, no
external model download needed) — used to pull relevant resume context
into interview question generation."""
import re
import numpy as np
import faiss
from sklearn.feature_extraction.text import TfidfVectorizer


def chunk_text(text, chunk_size=400, overlap=80):
    text = re.sub(r"\s+", " ", text).strip()
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start = end - overlap
    return [c for c in chunks if c.strip()]


class ResumeIndex:
    def __init__(self, resume_text):
        self.chunks = chunk_text(resume_text) if resume_text else []
        self.vectorizer = None
        self.index = None
        if self.chunks:
            self._build()

    def _build(self):
        self.vectorizer = TfidfVectorizer(stop_words="english", max_features=2048)
        matrix = self.vectorizer.fit_transform(self.chunks).toarray().astype("float32")
        faiss.normalize_L2(matrix)
        dim = matrix.shape[1]
        self.index = faiss.IndexFlatIP(dim)
        self.index.add(matrix)

    def search(self, query, k=3):
        if not self.chunks or self.index is None:
            return []
        q_vec = self.vectorizer.transform([query]).toarray().astype("float32")
        faiss.normalize_L2(q_vec)
        k = min(k, len(self.chunks))
        scores, idxs = self.index.search(q_vec, k)
        results = []
        for score, idx in zip(scores[0], idxs[0]):
            if idx == -1:
                continue
            results.append(self.chunks[idx])
        return results

    def top_context(self, role, k=3):
        """Grab the resume chunks most relevant to the target role, used
        as general context when generating the first few questions."""
        if not self.chunks:
            return ""
        results = self.search(role, k=k)
        return "\n---\n".join(results)

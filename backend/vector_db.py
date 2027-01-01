import json
import os
import math
import re
import unicodedata
import tempfile
from pathlib import Path
import urllib.request
import urllib.error

# Path configurations
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "resume_data.json")
CACHE_FILE = os.path.join(BASE_DIR, "embeddings_cache.json")

class LightweightVectorDB:
    def __init__(self, api_key: str = None, model: str = "openai/text-embedding-3-small"):
        self.api_key = api_key
        self.model = model
        self.chunks = []
        self.embeddings = [] # List of lists of floats
        self.load_data()

    def load_data(self):
        """Loads data and creates text chunks for vector indexing."""
        # Stage a replacement locally; malformed data must not destroy the
        # last usable index or expose a partially generated set of chunks.
        chunks = []
        if not os.path.exists(DATA_FILE):
            print(f"Data file {DATA_FILE} not found!")
            return

        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)

        # 1. Personal Summary chunk
        p = data.get("personal_info", {})
        chunks.append({
            "category": "summary",
            "content": f"Name: {p.get('name')}\nTitle: {p.get('title')}\nLocation: {p.get('location')}\nSummary: {p.get('summary')}"
        })

        # 2. Skills chunks
        skills = data.get("skills", {})
        for category, items in skills.items():
            cat_name = category.replace("_", " ").title()
            chunks.append({
                "category": f"skill_{category}",
                "content": f"Ayush Tiwari's skills in {cat_name}: {', '.join(items)}."
            })

        # 3. Experience chunks
        experience = data.get("experience", [])
        for exp in experience:
            highlights = "\n".join([f"- {h}" for h in exp.get("highlights", [])])
            chunks.append({
                "category": "experience",
                "content": f"Work Experience at {exp.get('company')} in {exp.get('location')}.\nRole: {exp.get('role')} ({exp.get('duration')}).\nHighlights:\n{highlights}"
            })

        # 4. Project chunks
        projects = data.get("projects", [])
        for proj in projects:
            details = "\n".join([f"- {d}" for d in proj.get("details", [])])
            chunks.append({
                "category": "project",
                "content": f"Project: {proj.get('name')} ({proj.get('date')}).\nTech Stack: {', '.join(proj.get('tech_stack', []))}.\nDetails:\n{details}"
            })

        # 5. Education chunks
        education = data.get("education", [])
        for edu in education:
            coursework = f"\nRelevant Coursework: {', '.join(edu.get('coursework', []))}" if edu.get("coursework") else ""
            chunks.append({
                "category": "education",
                "content": f"Education: {edu.get('institution')} ({edu.get('location')}).\nDegree: {edu.get('degree') or edu.get('branch') or ''} ({edu.get('duration')}).{coursework}"
            })

        # 6. Certifications chunk
        certs = data.get("certifications", [])
        chunks.append({
            "category": "certifications",
            "content": f"Ayush Tiwari's professional certifications:\n" + "\n".join([f"- {c}" for c in certs])
        })

        # 7. Achievements chunk
        achievements = data.get("key_achievements", [])
        chunks.append({
            "category": "achievements",
            "content": f"Key Achievements and Honors:\n" + "\n".join([f"- {a}" for a in achievements])
        })

        # 8. Predefined Q&As
        qa_pairs = data.get("qa_pairs", [])
        for qa in qa_pairs:
            chunks.append({
                "category": "qa",
                "content": f"Question: {qa.get('question')}\nAnswer: {qa.get('answer')}"
            })
        # Commit only after all chunks were generated successfully.
        self.chunks = chunks
        self.embeddings = []

    def fetch_embedding_remote(self, text: str) -> list:
        """Call OpenRouter Embeddings API using urllib to avoid dependency bloat."""
        if not isinstance(self.api_key, str) or not self.api_key.strip():
            raise ValueError("API key missing for embedding generation.")

        url = "https://openrouter.ai/api/v1/embeddings"
        payload = json.dumps({
            "model": self.model,
            "input": [text]
        }).encode("utf-8")

        req = urllib.request.Request(url, data=payload)
        req.add_header("Authorization", f"Bearer {self.api_key.strip()}")
        req.add_header("Content-Type", "application/json")
        req.add_header("HTTP-Referer", "https://localhost:8000")
        req.add_header("X-Title", "Ayush Tiwari Portfolio Twin")

        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                result = json.loads(response.read().decode("utf-8"))
                return result["data"][0]["embedding"]
        except Exception as e:
            # Queries and resume snippets can contain private information.
            # Do not log their contents or provider-supplied exception text.
            print(f"Embedding request failed: {type(e).__name__}")
            raise

    def build_index(self, force_rebuild=False):
        """Builds or loads the vector index from cache file."""
        if not force_rebuild and os.path.exists(CACHE_FILE):
            try:
                with open(CACHE_FILE, "r", encoding="utf-8") as f:
                    cache_data = json.load(f)
                    cached_embeddings = cache_data.get("embeddings")
                    valid_vectors = (
                        isinstance(cached_embeddings, list)
                        and len(cached_embeddings) == len(self.chunks)
                        and all(
                            isinstance(vector, list)
                            and bool(vector)
                            and any(value != 0 for value in vector)
                            and all(isinstance(value, (int, float)) and not isinstance(value, bool)
                                    and math.isfinite(value) for value in vector)
                            for vector in cached_embeddings
                        )
                        and len({len(vector) for vector in cached_embeddings}) <= 1
                    )
                    if (cache_data.get("model") == self.model
                            and cache_data.get("chunks") == self.chunks
                            and valid_vectors):
                        self.embeddings = cached_embeddings
                        print("Vector index loaded from cache.")
                        return
            except Exception as e:
                print(f"Failed to read embedding cache: {type(e).__name__}")

        # Offline mode needs no placeholder vectors or provider calls.
        if not isinstance(self.api_key, str) or not self.api_key.strip():
            self.embeddings = []
            return

        # If cache invalid or missing, build it
        print("Building vector index...")
        self.embeddings = []
        successful_embeddings = 0
        embedding_dimension = None

        for chunk in self.chunks:
            try:
                emb = self.fetch_embedding_remote(chunk["content"])
                if not self.valid_vector(emb) or not any(emb):
                    raise ValueError("Provider returned an invalid embedding")
                if embedding_dimension is None:
                    embedding_dimension = len(emb)
                elif len(emb) != embedding_dimension:
                    raise ValueError("Provider embedding dimensions changed")
                self.embeddings.append(emb)
                successful_embeddings += 1
            except Exception:
                # If remote fails, we will populate with placeholder vectors and rely on fallback keyword search
                self.embeddings.append([0.0] * 1536)

        # Do not persist partial results: placeholder vectors should be retried
        # on the next startup rather than permanently disabling embeddings.
        if self.chunks and successful_embeddings == len(self.chunks):
            try:
                self._save_cache()
                print("Vector index cached successfully.")
            except Exception as e:
                print(f"Failed to save embedding cache: {type(e).__name__}")

    def _save_cache(self):
        path = Path(CACHE_FILE)
        staged = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                             prefix=".embeddings-", delete=False) as stream:
                staged = Path(stream.name)
                json.dump({"model": self.model, "chunks": self.chunks, "embeddings": self.embeddings},
                          stream, indent=2, allow_nan=False)
            staged.replace(path)
        finally:
            if staged is not None:
                staged.unlink(missing_ok=True)

    @staticmethod
    def valid_vector(vector) -> bool:
        if not isinstance(vector, list) or not vector:
            return False
        try:
            return all(isinstance(value, (int, float)) and not isinstance(value, bool)
                       and math.isfinite(value) for value in vector)
        except OverflowError:
            return False

    def cosine_similarity(self, vec_a: list, vec_b: list) -> float:
        """Calculate cosine similarity for vectors in the same embedding space."""
        if not self.valid_vector(vec_a) or not self.valid_vector(vec_b) or len(vec_a) != len(vec_b):
            raise ValueError("Embedding vectors must be finite and have equal nonzero dimensions")
        scale_a = max(map(abs, vec_a))
        scale_b = max(map(abs, vec_b))
        if not scale_a or not scale_b:
            return 0.0
        scaled_a = [value / scale_a for value in vec_a]
        scaled_b = [value / scale_b for value in vec_b]
        dot_product = math.fsum(a * b for a, b in zip(scaled_a, scaled_b))
        similarity = dot_product / (math.hypot(*scaled_a) * math.hypot(*scaled_b))
        return max(-1.0, min(1.0, similarity))

    def keyword_overlap_score(self, query: str, doc: str) -> float:
        """Fraction of query terms found in a document, excluding stop words."""
        stop_words = {"the", "a", "an", "and", "or", "but", "in", "on", "at", "for", "with", "is", "are", "was", "were", "to", "of", "about", "ayush", "tiwari"}
        def terms(text):
            normalized = unicodedata.normalize("NFKC", text).casefold()
            tokens = re.findall(r"[^\W_]+(?:\+\+|#)?", normalized)
            return {word for word in tokens if word not in stop_words}

        query_words = terms(query)
        doc_words = terms(doc)
        
        if not query_words:
            return 0.0
        
        intersection = query_words.intersection(doc_words)
        return len(intersection) / len(query_words)

    def search(self, query: str, limit: int = 3) -> list:
        """Rank with embeddings when available, otherwise by local keyword overlap."""
        if not isinstance(query, str):
            raise ValueError("Search query must be text")
        if type(limit) is not int or limit < 0:
            raise ValueError("Search limit must be a nonnegative integer")
        if not query.strip() or limit == 0 or not self.chunks:
            return []
        results = []
        # Cosine and keyword overlap scores are not interchangeable. A partial
        # index therefore uses one local ranking mode for the entire query.
        has_index = (
            len(self.embeddings) == len(self.chunks)
            and all(self.valid_vector(vector) and any(vector) for vector in self.embeddings)
            and len({len(vector) for vector in self.embeddings}) == 1
        )
        query_vector = None
        if self.api_key and has_index:
            try:
                query_vector = self.fetch_embedding_remote(query)
            except Exception:
                print("OpenRouter Embeddings API failed. Falling back to keyword search.")
        use_fallback = (
            not has_index or not self.valid_vector(query_vector) or not any(query_vector)
            or len(query_vector) != len(self.embeddings[0])
        )

        for i, chunk in enumerate(self.chunks):
            if use_fallback:
                # If embeddings failed or not available, use keyword overlap score
                score = self.keyword_overlap_score(query, chunk["content"])
            else:
                # Calculate cosine similarity
                score = self.cosine_similarity(query_vector, self.embeddings[i])
                
            results.append((score, chunk))

        # Sort by score descending
        results.sort(key=lambda x: x[0], reverse=True)
        return [dict(chunk) for score, chunk in results[:limit] if score > 0.05]

# Simple execution test
if __name__ == "__main__":
    db = LightweightVectorDB()
    print(f"Chunks loaded: {len(db.chunks)}")
    for i, c in enumerate(db.chunks[:3]):
        print(f"Chunk {i+1} [{c['category']}]: {c['content'][:60]}...")


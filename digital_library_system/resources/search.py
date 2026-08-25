import json
from pathlib import Path

import faiss
import numpy as np
from django.conf import settings
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer

from .models import AcademicResource

MODEL_NAME = "all-MiniLM-L6-v2"
INDEX_DIR = Path(settings.BASE_DIR) / "search_index"
INDEX_FILE = INDEX_DIR / "resources.faiss"
MAPPING_FILE = INDEX_DIR / "resources.json"
_model = None


def get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)
    return _model


def extract_resource_text(resource):
    text_parts = [resource.searchable_text()]
    if resource.file and resource.file.name.lower().endswith(".pdf"):
        try:
            reader = PdfReader(resource.file.path)
            text_parts.extend(page.extract_text() or "" for page in reader.pages[:20])
        except (FileNotFoundError, OSError, ValueError):
            pass
    return "\n".join(part for part in text_parts if part).strip()


def rebuild_index(queryset=None):
    resources = list((queryset or AcademicResource.objects.all()).order_by("pk"))
    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    if not resources:
        if INDEX_FILE.exists():
            INDEX_FILE.unlink()
        MAPPING_FILE.write_text(json.dumps({"resource_ids": [], "model": MODEL_NAME}), encoding="utf-8")
        return 0
    texts = [extract_resource_text(resource) for resource in resources]
    embeddings = get_model().encode(texts, convert_to_numpy=True, normalize_embeddings=True, show_progress_bar=False)
    embeddings = np.asarray(embeddings, dtype="float32")
    index = faiss.IndexFlatIP(embeddings.shape[1])
    index.add(embeddings)
    faiss.write_index(index, str(INDEX_FILE))
    MAPPING_FILE.write_text(json.dumps({"resource_ids": [resource.pk for resource in resources], "model": MODEL_NAME}), encoding="utf-8")
    AcademicResource.objects.filter(pk__in=[resource.pk for resource in resources]).update(embedding_ready=True)
    return len(resources)


def semantic_search(query, limit=20, min_score=0.15):
    if not INDEX_FILE.exists() or not MAPPING_FILE.exists():
        return None
    payload = json.loads(MAPPING_FILE.read_text(encoding="utf-8"))
    resource_ids = payload.get("resource_ids", [])
    if not resource_ids:
        return []
    index = faiss.read_index(str(INDEX_FILE))
    query_embedding = get_model().encode([query], convert_to_numpy=True, normalize_embeddings=True).astype("float32")
    scores, positions = index.search(query_embedding, min(limit, len(resource_ids)))
    return [resource_ids[position] for score, position in zip(scores[0], positions[0]) if position >= 0 and score >= min_score]

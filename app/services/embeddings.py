"""
Embedding service for retrieval.

The configured fastembed model is loaded lazily and kept warm after the first
call. For E5-family models, retrieval quality depends on using "query:" and
"passage:" prefixes, so this wrapper centralizes that behavior.
"""

import logging
import os
from typing import Literal

# Must be set before fastembed/huggingface_hub is imported. On Windows,
# creating the cache's symlinks requires Developer Mode or admin rights;
# without it, huggingface_hub's symlink-then-fallback path leaves the
# cache inconsistently populated (different files missing on different
# runs). Forcing real file copies avoids the symlink step entirely.
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS", "1")

from fastembed import TextEmbedding

from app.config import settings

logger = logging.getLogger(__name__)

EmbeddingInputType = Literal["query", "passage"]

_model: TextEmbedding | None = None


def get_model() -> TextEmbedding:
    global _model
    # Ich lade das Modell beim ersten Aufruf und verwende es danach erneut.
    if _model is None:
        logger.info("Loading embedding model: %s", settings.embedding_model)
        _model = TextEmbedding(model_name=settings.embedding_model)
        logger.info("Embedding model loaded")
    return _model


def _prepare_text(text: str, input_type: EmbeddingInputType) -> str:
    normalized = " ".join(text.split())
    model_name = settings.embedding_model.lower()
    # Für das E5-Modell unterscheide ich Suchanfragen (query) und Dokumente (passage).
    if "e5" in model_name:
        prefix = "query" if input_type == "query" else "passage"
        return f"{prefix}: {normalized}"
    return normalized


def embed_texts(
    texts: list[str],
    input_type: EmbeddingInputType = "passage",
) -> list[list[float]]:
    """Embed multiple texts as query or passage vectors."""
    if not texts:
        return []

    model = get_model()
    prepared = [_prepare_text(text, input_type) for text in texts]
    # Ich erzeuge die Embeddings lokal auf dem Server, ohne externe Embedding-API.
    embeddings = list(model.embed(prepared))
    vectors = [vec.tolist() for vec in embeddings]

    # Ich prüfe, ob jeder Vektor die konfigurierten 1024 Dimensionen besitzt.
    for vector in vectors:
        if len(vector) != settings.embedding_dimensions:
            raise ValueError(
                "Embedding dimension mismatch: "
                f"expected {settings.embedding_dimensions}, got {len(vector)}"
            )

    return vectors


def embed_text(text: str, input_type: EmbeddingInputType = "query") -> list[float]:
    """Embed a single text as a query vector by default."""
    return embed_texts([text], input_type=input_type)[0]

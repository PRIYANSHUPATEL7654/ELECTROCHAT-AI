"""Local, zero-cost document ingestion and retrieval for grounded answers."""

import base64
import hashlib
import html
import math
import re
import zipfile
from io import BytesIO
from xml.etree import ElementTree

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import KnowledgeChunk, KnowledgeDocument


def extract_text_from_file(filename: str, content: bytes) -> str:
    """Extract conservative text from plain text, DOCX, or simple text PDFs.

    This intentionally avoids paid services and heavyweight dependencies. DOCX
    files are parsed from their XML package. PDFs are handled when text is
    present as literal PDF string operators; scanned or compressed PDFs remain
    an explicit limitation until an approved parser is introduced.
    """
    suffix = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if suffix in {"txt", "md", "csv", "json"}:
        return content.decode("utf-8", errors="replace")

    if suffix == "docx":
        with zipfile.ZipFile(BytesIO(content)) as archive:
            xml = archive.read("word/document.xml")
        root = ElementTree.fromstring(xml)
        parts = [node.text for node in root.iter() if node.text]
        return html.unescape(" ".join(parts))

    if suffix == "pdf":
        strings = re.findall(rb"\(((?:\\.|[^\\)])*)\)", content)
        decoded = []
        for value in strings:
            text = value.replace(rb"\\(", b"(").replace(rb"\\)", b")")
            text = text.replace(rb"\\n", b"\n").replace(rb"\\r", b"\r")
            decoded.append(text.decode("latin-1", errors="replace"))
        return " ".join(decoded)

    raise ValueError("Unsupported document type. Use TXT, MD, CSV, JSON, DOCX, or PDF.")


def decode_file_content(content_base64: str) -> bytes:
    try:
        return base64.b64decode(content_base64, validate=True)
    except (ValueError, TypeError) as exc:
        raise ValueError("content_base64 must contain valid base64 data") from exc


def tokenize(value: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[a-z0-9]{3,}", value.lower())
        if token not in {"the", "and", "for", "with", "this", "that"}
    }


def hashed_vector(value: str, dimensions: int = 128) -> list[float]:
    """Build a deterministic local feature vector without an embedding service.

    Token and character-trigram features make retrieval a little more tolerant
    of wording variants while remaining reproducible and zero-cost. This is a
    ranking aid, not a semantic model and is never presented as one.
    """
    normalized = re.sub(r"\s+", " ", value.lower()).strip()
    features = set(tokenize(normalized))
    padded = f"  {normalized}  "
    features.update(padded[index:index + 3] for index in range(max(0, len(padded) - 2)))
    vector = [0.0] * dimensions
    for feature in features:
        digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
        index = int.from_bytes(digest[:4], "big") % dimensions
        vector[index] += -1.0 if digest[4] & 1 else 1.0
    norm = math.sqrt(sum(value * value for value in vector))
    return [value / norm for value in vector] if norm else vector


def cosine_similarity(left: list[float], right: list[float]) -> float:
    return sum(a * b for a, b in zip(left, right))


def chunk_text(content: str, size: int = 700, overlap: int = 100) -> list[str]:
    normalized = re.sub(r"\s+", " ", content).strip()
    if not normalized:
        return []
    chunks = []
    start = 0
    while start < len(normalized):
        end = min(len(normalized), start + size)
        chunks.append(normalized[start:end])
        if end == len(normalized):
            break
        start = max(start + 1, end - overlap)
    return chunks


def ingest_document(db: Session, *, title: str, content: str, source_type: str = "synthetic_text", product_id: int | None = None) -> KnowledgeDocument:
    document = KnowledgeDocument(title=title.strip(), content=content.strip(), source_type=source_type, product_id=product_id)
    document.chunks = [KnowledgeChunk(chunk_index=index, text=text) for index, text in enumerate(chunk_text(content))]
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


def ingest_file(
    db: Session,
    *,
    filename: str,
    content: bytes,
    source_type: str = "uploaded_document",
    product_id: int | None = None,
) -> KnowledgeDocument:
    text = extract_text_from_file(filename, content).strip()
    if len(text) < 20:
        raise ValueError("The uploaded document did not contain enough readable text")
    return ingest_document(
        db,
        title=filename,
        content=text,
        source_type=source_type,
        product_id=product_id,
    )


def retrieve_documents(db: Session, query: str, *, product_id: int | None = None, top_k: int = 4) -> list[dict]:
    query_tokens = tokenize(query)
    if not query_tokens:
        return []
    query_vector = hashed_vector(query)
    stmt = select(KnowledgeChunk, KnowledgeDocument).join(KnowledgeDocument)
    if product_id is not None:
        stmt = stmt.where((KnowledgeDocument.product_id == product_id) | (KnowledgeDocument.product_id.is_(None)))
    results = []
    for chunk, document in db.execute(stmt).all():
        overlap = query_tokens.intersection(tokenize(chunk.text))
        vector_score = max(0.0, cosine_similarity(query_vector, hashed_vector(chunk.text)))
        if not overlap and vector_score < 0.12:
            continue
        lexical_score = len(overlap) / max(1, len(query_tokens))
        score = min(1.0, lexical_score * 0.7 + vector_score * 0.3)
        results.append({
            "document_id": document.id,
            "title": document.title,
            "source_type": document.source_type,
            "product_id": document.product_id,
            "chunk_index": chunk.chunk_index,
            "text": chunk.text,
            "score": round(score, 4),
            "lexical_overlap": len(overlap),
            "local_vector_score": round(vector_score, 4),
        })
    return sorted(results, key=lambda item: item["score"], reverse=True)[: max(1, min(top_k, 8))]

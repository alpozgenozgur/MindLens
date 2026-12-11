import hashlib
import json
import math
import os
import re
import sqlite3
import threading
import time
import unicodedata
from collections import Counter
from dataclasses import dataclass

from .config import DEFAULT_EMBEDDING, DEFAULT_EMBEDDING_REVISION, Settings
from .contracts import Psychologist
from .corpus import PROFILES, REVIEW_STATES, Chunk, Corpus

# Concept names and synonyms, scoped by topic. No evaluation prompts are used at runtime.
ALIASES = {
    "defense-mechanisms": "savunma mekanizması|savunma mekanizmaları|defense mechanism|defense mechanisms|rationalization",
    "early-experiences": "erken dönem deneyimleri|early experiences|early relationships",
    "id-ego-superego": "süperego|üstbenlik|altbenlik|superego|id ego",
    "internal-conflicts": "içsel çatışma|arada kaldım|internal conflict|competing wishes",
    "repeating-patterns": "tekrarlayan örüntüler|yineleme zorlantısı|aynı döngü|repetition compulsion",
    "repression": "bastırma|bilinçdışı bastırma|repression|suppression",
    "transference": "aktarım|transference",
    "unconscious-processes": "bilinçdışı süreçler|unconscious processes",
    "collective-unconscious-and-archetypes": "kolektif bilinçdışı|arketip|archetype|collective unconscious",
    "complexes-and-emotional-patterns": "duygusal yüklü kompleks|kompleks|feeling toned complex",
    "conscious-and-personal-unconscious": "kişisel bilinçdışı|personal unconscious",
    "dreams-symbols-and-meaning": "rüya|rüyalar|sembol|eşzamanlılık|synchronicity|dream symbol",
    "individuation-and-integration": "bireyleşme|psikolojik bütünleşme|individuation",
    "persona-and-social-identity": "persona|toplumsal rol|sosyal maske|social mask",
    "psychological-types": "içedönüklük|dışadönüklük|psikolojik tipler|introversion|extraversion",
    "shadow-and-disowned-aspects": "gölge|yansıtma|shadow|projection",
    "actualizing-tendency-and-organismic-valuing": "gerçekleşme eğilimi|organizmik değerleme|organismic valuing|actualizing tendency",
    "congruence-and-genuineness": "içtenlik|sahicilik|genuineness|congruence",
    "empathic-understanding": "empatik anlayış|empati|empathic understanding",
    "incongruence-and-psychological-tension": "uyumsuzluk|içsel gerilim|incongruence",
    "internal-locus-and-personal-choice": "iç değerlendirme odağı|içsel değerlendirme odağı|internal locus",
    "person-centered-helping-relationship": "kişi merkezli|altı koşul|person centered|six conditions",
    "positive-regard-and-conditions-of-worth": "koşulsuz olumlu kabul|değer koşulları|positive regard|conditions of worth",
    "self-concept-and-self-experience": "benlik kavramı|ideal benlik|self concept|ideal self",
}


def fold(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.casefold().replace("ı", "i"))
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def words(text: str) -> list[str]:
    return re.findall(r"[a-z]+", fold(text))


STOP = set("""the and are how what for can you this they was when have with from about does into
someone their like would will my our your that it's them did could should some very who which
bir ben sen bu da de ile gibi için ne nasıl çok neden mı mi mu ama daha olan olarak bunu göre""".split())
STOP = {fold(word) for word in STOP}


def terms(text: str) -> list[str]:
    return [word for word in words(text) if len(word) > 2 and word not in STOP]


class Embedder:
    def __init__(self, settings: Settings):
        os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
        import torch
        from sentence_transformers import SentenceTransformer

        torch.set_num_threads(min(4, torch.get_num_threads()))
        name = settings.embedding_model
        prefix = settings.embedding_prefix
        if prefix not in {"auto", "e5", "none"}:
            raise ValueError("EMBEDDING_PREFIX must be auto, e5 or none")
        self.e5_prefix = prefix == "e5" or (prefix == "auto" and "e5" in name.lower())
        pin = settings.embedding_revision or (DEFAULT_EMBEDDING_REVISION if name == DEFAULT_EMBEDDING else None)
        self.model = SentenceTransformer(name, device="cpu", revision=pin,
                                         cache_folder=settings.embedding_cache, trust_remote_code=False)
        revision = pin or str(tuple(
            getattr(module.auto_model.config, "_commit_hash", None)
            for module in self.model.children()
            if getattr(getattr(module, "auto_model", None), "config", None) is not None
        ))
        dimension = (self.model.get_embedding_dimension() if hasattr(self.model, "get_embedding_dimension")
                     else self.model.get_sentence_embedding_dimension())
        self.identity = f"{name}/{revision}/{self.e5_prefix}/{dimension}"
        self.lock = threading.Lock()

    def encode(self, texts: list[str], *, query: bool = False) -> list[list[float]]:
        prefix = ("query: " if query else "passage: ") if self.e5_prefix else ""
        with self.lock:
            return self.model.encode([prefix + item for item in texts],
                                     normalize_embeddings=True, show_progress_bar=False).tolist()


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float
    dense_score: float = 0.0
    keyword_score: float = 0.0


class Retriever:
    def __init__(self, corpus: Corpus, settings: Settings, embedder=None):
        self.corpus = corpus
        self.settings = settings
        self.embedder = embedder
        self.index_id = None
        self.lock = threading.Lock()
        self.retry_at = 0.0
        self.term_counts = {c.chunk_id: Counter(terms(c.embedding_text)) for c in corpus.chunks}
        self.aliases = {topic: [" ".join(words(alias)) for alias in aliases.split("|")]
                        for topic, aliases in ALIASES.items()}

    def ready(self, *, required: bool = False) -> bool:
        with self.lock:
            if self.index_id is not None:
                return True
            if not required and time.monotonic() < self.retry_at:
                return False
            try:
                self.embedder = self.embedder or Embedder(self.settings)
                index_id = hashlib.sha256(f"{self.corpus.digest}|{self.embedder.identity}".encode()).hexdigest()
                self.build_index(index_id)
                self.index_id = index_id
                return True
            except Exception:
                self.retry_at = time.monotonic() + 120
                if required:
                    raise
                return False

    def build_index(self, index_id: str) -> None:
        path = self.settings.vector_path
        path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(path, timeout=30) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS vectors (
                build TEXT, chunk_id TEXT, psychologist TEXT, version TEXT, review_state TEXT,
                section_type TEXT, source_ids TEXT, content_hash TEXT, embedding TEXT,
                PRIMARY KEY (build, chunk_id))""")
            count, = db.execute("SELECT count(*) FROM vectors WHERE build = ?", (index_id,)).fetchone()
            if count == len(self.corpus.chunks):
                return
        embeddings = self.embedder.encode([chunk.embedding_text for chunk in self.corpus.chunks])
        rows = [
            (index_id, c.chunk_id, c.psychologist_id, c.content_version, c.review_state, c.section_type,
             json.dumps(c.source_ids), c.content_hash, json.dumps(vector))
            for c, vector in zip(self.corpus.chunks, embeddings, strict=True)
        ]
        with sqlite3.connect(path, timeout=30) as db:
            db.execute("DELETE FROM vectors WHERE build = ?", (index_id,))
            db.executemany("INSERT INTO vectors VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)

    def lexical_scores(self, query: str, chunks: list[Chunk]) -> dict[str, float]:
        phrase = f" {' '.join(words(query))} "
        query_terms = set(terms(query))
        frequencies = Counter(term for chunk in chunks for term in self.term_counts[chunk.chunk_id])
        scores = {}
        for chunk in chunks:
            counts = self.term_counts[chunk.chunk_id]
            lexical = sum(math.log1p(len(chunks) / frequencies[term]) * counts[term] / (counts[term] + 1)
                          for term in query_terms & counts.keys())
            alias = max((len(item.split()) for item in self.aliases.get(chunk.topic_id, [])
                         if f" {item} " in phrase), default=0)
            scores[chunk.chunk_id] = min(1.0, 0.12 * lexical + 0.35 * min(alias, 2))
        return scores

    def rank(self, query: str, profile: Psychologist, *, advanced: bool = False,
             required: bool = False, preferred_section: str | None = None,
             force_lexical: bool = False) -> tuple[str, list[Hit]]:
        chunks = [chunk for chunk in self.corpus.chunks if self.corpus.in_scope(chunk, profile)]
        lexical = self.lexical_scores(query, chunks)
        scores = None
        if not force_lexical and self.ready(required=required):
            try:
                vector, = self.embedder.encode([query], query=True)
                expected = {chunk.chunk_id: chunk.content_hash for chunk in chunks}
                with sqlite3.connect(self.settings.vector_path) as db:
                    rows = db.execute("""SELECT chunk_id, content_hash, embedding FROM vectors
                        WHERE build = ? AND psychologist = ? AND version = ? AND review_state IN (?, ?)""",
                                      (self.index_id, profile, PROFILES[profile][2], *REVIEW_STATES)).fetchall()
                scores = {identifier: sum(a * b for a, b in zip(vector, json.loads(raw), strict=True))
                          for identifier, content_hash, raw in rows if expected.get(identifier) == content_hash}
                if scores.keys() != expected.keys():
                    raise ValueError("Incomplete scoped vector index")
            except Exception:
                if required:
                    raise
                scores = None
        hits = []
        for chunk in chunks:
            keyword = lexical[chunk.chunk_id]
            dense = scores[chunk.chunk_id] if scores is not None else 0.0
            score = dense if scores is not None else keyword
            if advanced and scores is not None:
                score += 0.065 * keyword
            if preferred_section == chunk.section_type and (advanced or scores is None):
                score += 0.023
            hits.append(Hit(chunk, score, dense, keyword))
        return ("advanced" if advanced else "basic") if scores is not None else "lexical", sorted(
            hits, key=lambda hit: (-hit.score, hit.chunk.chunk_id))

    def relevant(self, engine: str, hits: list[Hit], *, evidence_query: str | None = None) -> list[Hit]:
        if not hits:
            return []
        relevant = [
            hit for hit in hits[:3]
            if ((engine == "lexical" and hit.keyword_score >= 0.32)
                or (engine != "lexical" and (hit.dense_score >= self.settings.dense_cutoff
                                             or (engine == "advanced" and hit.keyword_score >= 0.70))))
            and hit.score >= hits[0].score - 0.07
        ]
        if not evidence_query:
            return relevant
        phrase = f" {' '.join(words(evidence_query))} "
        scored_topics = {hit.chunk.topic_id for hit in hits}
        explicit_topics = [topic for topic, aliases in self.aliases.items()
                           if topic in scored_topics and any(f" {alias} " in phrase for alias in aliases)]
        if not 1 <= len(explicit_topics) <= 2:
            return relevant
        # A research question about named concepts needs evidence for each.
        # Keep the ranker unchanged and re-use only already scoped candidates.
        evidence = [hit for topic in explicit_topics for hit in hits
                    if hit.chunk.topic_id == topic and hit.chunk.section_type == "evidence"]
        theory = [hit for hit in hits if hit.chunk.topic_id in explicit_topics
                  and hit.chunk.section_type == "theory"]
        return (evidence + theory)[:3] or relevant

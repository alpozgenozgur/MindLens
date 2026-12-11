import hashlib
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import urlsplit

import yaml

from .config import ROOT
from .contracts import Citation, PassageReference, Psychologist

PROFILES: dict[Psychologist, tuple[str, str, str]] = {
    "freud": ("Sigmund Freud", "1.1.0", "1.0.0"),
    "jung": ("Carl G. Jung", "1.0.0", "1.0.0"),
    "rogers": ("Carl Rogers", "1.0.0", "1.0.0"),
}
REVIEW_STATES = ("pending_project_review", "approved")
SECTIONS = ("Theory", "Evidence", "Practice")
ORIGIN = "original_mindlens_educational_synthesis"


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    document_id: str
    topic_id: str
    psychologist_id: str
    content_version: str
    review_state: str
    origin: str
    language: str
    section_type: str
    source_ids: tuple[str, ...]
    source_path: str
    title: str
    prose: str
    keywords: tuple[str, ...]
    content_hash: str

    @property
    def embedding_text(self) -> str:
        return f"{self.title}\n{self.section_type.title()}\n{self.prose}"

    def reference(self, registry: dict[str, Citation]) -> PassageReference:
        return PassageReference(chunk_id=self.chunk_id, title=self.title, section=self.section_type,
                                sources=[registry[source_id] for source_id in self.source_ids])


class Corpus:
    def __init__(self, root: Path = ROOT / "assets"):
        self.mindsets = {}
        self.registries = {}
        chunks = []
        for profile, (_, profile_version, content_version) in PROFILES.items():
            package = root / f"mindlens-{profile}"
            mindset = (package / f"{profile}-mindset.md").read_text(encoding="utf-8-sig")
            if f"**Version** — {profile_version}" not in mindset:
                raise ValueError(f"Unexpected {profile} profile version")
            self.mindsets[profile] = mindset
            registry = json.loads((package / "source-registry.json").read_text(encoding="utf-8-sig"))["sources"]
            self.registries[profile] = {
                key: Citation(id=key, title=record["citation"], url=record["url"])
                for key, record in registry.items()
                if record["verification_status"] == "verified_record"
                and urlsplit(record["url"]).scheme == "https" and urlsplit(record["url"]).hostname
            }
            documents = sorted((package / "knowledge").glob("*.md"))
            if len(documents) != 8:
                raise ValueError(f"Expected eight knowledge notes for {profile}")
            for path in documents:
                chunks.extend(load_note(path, root, profile, content_version, self.registries[profile]))
        self.chunks = tuple(chunks)
        self.by_id = {chunk.chunk_id: chunk for chunk in chunks}
        if len(self.by_id) != len(chunks):
            raise ValueError("Duplicate chunk IDs")
        self.digest = hashlib.sha256(json.dumps([asdict(c) for c in chunks],
                                                 sort_keys=True).encode()).hexdigest()

    def in_scope(self, chunk: Chunk, profile: Psychologist) -> bool:
        return (chunk.psychologist_id == profile and chunk.content_version == PROFILES[profile][2]
                and chunk.review_state in REVIEW_STATES and self.by_id.get(chunk.chunk_id) == chunk)


def load_note(path, root, profile, version, registry):
    text = path.read_text(encoding="utf-8-sig")
    match = re.fullmatch(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if match is None:
        raise ValueError(f"Missing front matter in {path.name}")
    meta = yaml.safe_load(match[1])
    if (meta["schema_version"] != 1 or meta["psychologist_id"] != profile or meta["language"] != "en"
            or meta["content_version"] != version or meta["review_state"] not in REVIEW_STATES
            or meta["origin"] != ORIGIN or meta["document_id"] != f"{profile}.{meta['topic_id']}"):
        raise ValueError(f"Invalid metadata in {path.name}")
    intro, *sections = re.split(r"^## ([^\n]+)\n", match[2], flags=re.M)
    title = re.search(r"^# (.+)$", intro, re.M)[1]
    found = set()
    used_sources = set()
    for heading, body in zip(sections[::2], sections[1::2]):
        if heading not in SECTIONS:
            continue
        source_line, _, prose = body.strip().partition("\n")
        source_ids = tuple(item.strip() for item in source_line.removeprefix("Sources:").split(","))
        if (heading in found or not source_line.startswith("Sources: ") or not prose.strip()
                or len(set(source_ids)) != len(source_ids) or not set(source_ids) <= registry.keys()):
            raise ValueError(f"Invalid {heading} section in {path.name}")
        found.add(heading)
        used_sources.update(source_ids)
        yield Chunk(
            chunk_id=f"{meta['document_id']}.{heading.lower()}", document_id=meta["document_id"],
            topic_id=meta["topic_id"], psychologist_id=profile, content_version=version,
            review_state=meta["review_state"], origin=meta["origin"], language="en",
            section_type=heading.lower(), source_ids=source_ids, source_path=path.relative_to(root).as_posix(),
            title=title, prose=prose.strip(), keywords=tuple(meta["keywords"]),
            content_hash=hashlib.sha256(prose.strip().encode()).hexdigest(),
        )
    if found != set(SECTIONS) or used_sources != set(meta["source_ids"]):
        raise ValueError(f"Missing section or inconsistent sources in {path.name}")

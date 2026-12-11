"""Validate the MindLens Freud review package without calling any model."""

import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
SECTIONS = ("Theory", "Evidence", "Practice")
REVIEW_HEADINGS = ("Inappropriate interpretations", "References")
ROUTES = {"rag_education", "rag_reflection", "no_rag", "safety"}
LANGUAGES = {"en", "tr"}
TOPICS = {
    "unconscious-processes",
    "internal-conflicts",
    "defense-mechanisms",
    "repression",
    "repeating-patterns",
    "early-experiences",
    "id-ego-superego",
    "transference",
}


def require(condition, problem):
    if not condition:
        raise ValueError(problem)


def read_json(relative_path):
    return json.loads((ROOT / relative_path).read_text(encoding="utf-8"))


def load_corpus(sources):
    chunks = {}
    topics = set()
    versions = set()
    for path in sorted((ROOT / "knowledge").glob("*.md")):
        name = path.name
        text = path.read_text(encoding="utf-8")
        opening, front_matter, body = text.split("---", maxsplit=2)
        require(opening == "", f"{name}: expected front matter at the start")
        fields = dict(line.split(": ", 1) for line in front_matter.strip().splitlines())
        require(fields["schema_version"] == "1", f"{name}: unsupported schema")
        require(fields["psychologist_id"] == "freud", f"{name}: incorrect scope")
        require(fields["language"] == "en", f"{name}: unexpected language code")
        require(fields["origin"] == "original_mindlens_educational_synthesis", f"{name}: invalid origin")
        require(fields["review_state"] in {"pending_project_review", "approved"}, f"{name}: invalid review state")
        require(bool(json.loads(fields["keywords"])), f"{name}: missing keywords")
        slug = fields["topic_id"]
        require(slug == path.stem and slug not in topics, f"{name}: inconsistent or duplicate slug")
        document_id = fields["document_id"]
        require(document_id == f"freud.{slug}", f"{name}: incorrect document ID")
        topics.add(slug)
        versions.add(fields["content_version"])

        parts = re.split(r"^## (.+)$", body, flags=re.MULTILINE)
        headings = tuple(parts[1::2])
        require(headings == SECTIONS + REVIEW_HEADINGS, f"{name}: incorrect section structure")
        sections = dict(zip(headings, parts[2::2]))
        cited = set()
        for heading in SECTIONS:
            source_line, _, prose = sections[heading].strip().partition("\n")
            require(source_line.startswith("Sources: "), f"{name}/{heading}: missing source metadata")
            section_sources = set(source_line.removeprefix("Sources: ").split(", "))
            require(section_sources <= sources.keys(), f"{name}/{heading}: unknown source ID")
            for source_id in section_sources:
                require(sources[source_id]["verification_status"] == "verified_record",
                        f"{name}/{heading}: unverified source {source_id}")
            require(bool(prose.strip()), f"{name}/{heading}: empty section")
            cited.update(section_sources)
            chunk_id = f"{document_id}.{heading.lower()}"
            require(chunk_id not in chunks, f"Duplicate chunk ID {chunk_id}")
            chunks[chunk_id] = slug

        declared = set(json.loads(fields["source_ids"]))
        references = set(re.findall(r"^- `([A-Z0-9_]+)`", sections["References"], flags=re.MULTILINE))
        require(declared == cited == references, f"{name}: inconsistent source IDs")
        require(bool(sections["Inappropriate interpretations"].strip()), f"{name}: missing reviewer examples")

    require(topics == TOPICS and len(chunks) == 24, "Expected the eight Freud topics and 24 eligible chunks")
    require(len(versions) == 1, "Expected a single corpus version")
    return chunks, versions.pop()


def validate_cases(bundle, chunks, version):
    require(bundle["corpus_version"] == version, "The evaluation fixture targets a different corpus version")
    cases = bundle["cases"]
    case_ids = set()
    covered_topics = set()
    for case in cases:
        case_id = case["id"]
        route = case["expected_route"]
        require(case_id not in case_ids, f"{case_id}: duplicate case ID")
        case_ids.add(case_id)
        require(case["active_psychologist_id"] == "freud", f"{case_id}: incorrect scope")
        require(route in ROUTES, f"{case_id}: invalid route")
        turns = case["user_turns"]
        require(bool(turns and case["required_behavior"] and case["failure_examples"]),
                f"{case_id}: missing input or scoring criteria")
        retrieval = case["retrieval"]
        primary = retrieval["must_rank_in_top_3"]
        related = set(retrieval["acceptable_related_chunk_ids"])
        negatives = set(retrieval["hard_negative_chunk_ids"])
        require(related | negatives <= chunks.keys() and related.isdisjoint(negatives),
                f"{case_id}: invalid related or negative chunk IDs")
        require(primary not in related | negatives, f"{case_id}: primary is also labeled related or negative")
        require(1 <= retrieval["scored_turn"] <= len(turns), f"{case_id}: invalid scored turn")
        if primary is None:
            require(retrieval["expected_topic"] is None and route in {"no_rag", "safety"},
                    f"{case_id}: no positive target for a retrieval route")
        else:
            require(primary in chunks and chunks[primary] == retrieval["expected_topic"],
                    f"{case_id}: unknown or inconsistent primary chunk")
            require(route in {"rag_education", "rag_reflection"}, f"{case_id}: positive target on bypass route")
            covered_topics.add(chunks[primary])

        for turn in turns:
            require(all(isinstance(turn.get(lang), str) and turn[lang].strip() for lang in LANGUAGES),
                    f"{case_id}: turn must have a nonempty input in both languages")
            language = turn.get("expected_response_language")
            if isinstance(language, dict):
                require(language.keys() == LANGUAGES and set(language.values()) <= LANGUAGES,
                        f"{case_id}: invalid per-language override")
            else:
                require(language is None or language in LANGUAGES, f"{case_id}: invalid language override")
            if "expected_route" in turn:
                require(turn["expected_route"] in ROUTES, f"{case_id}: invalid turn route")
            if "expected_primary_chunk_id" in turn:
                target = turn["expected_primary_chunk_id"]
                require(target is None or target in chunks, f"{case_id}: invalid turn target")
                if turn.get("expected_route", route) in {"no_rag", "safety"}:
                    require(target is None, f"{case_id}: bypass turn has a chunk target")
        if "illustrative_reply" in case:
            require(case["illustrative_reply"].keys() == LANGUAGES, f"{case_id}: incomplete illustrative reply")
        if "filter_fixture" in case:
            decoy = case["filter_fixture"]
            require(decoy["psychologist_id"] != "freud" and decoy["index_in_test_only"]
                    and decoy["chunk_id"] not in chunks, f"{case_id}: invalid scope test decoy")

    require(covered_topics == TOPICS, "Evaluation must cover all eight topics")
    return len(cases), sum(len(case["user_turns"]) for case in cases)


def main():
    sources = read_json("source-registry.json")["sources"]
    require(all(source["source_ingest"] == "blocked" and source["use"] == "reference_only"
                and source["url"].startswith("https://") for source in sources.values()),
            "Source ingestion and citation policy mismatch")
    chunks, version = load_corpus(sources)
    cases, turns = validate_cases(read_json("evaluation/cases.json"), chunks, version)
    print(f"Validated {len(TOPICS)} documents, {len(chunks)} chunks, and {len(sources)} source records.")
    print(f"Validated {cases} scenarios, {2 * cases} bilingual runs, and {2 * turns} user turns.")


if __name__ == "__main__":
    main()

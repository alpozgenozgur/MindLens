"""Validate the Rogers corpus and bilingual evaluation fixtures without a model."""

import argparse
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
PERSPECTIVE = "rogers"
PROFILES = {"freud", "jung", "rogers"}
SECTIONS = ("Theory", "Evidence", "Practice")
REVIEW_HEADINGS = ("Inappropriate interpretations", "References")
RAG_ROUTES = {"rag_education", "rag_reflection"}
BYPASS_ROUTES = {"no_rag", "safety"}
LANGUAGES = {"en", "tr"}
TOPICS = {
    "self-concept-and-self-experience",
    "incongruence-and-psychological-tension",
    "positive-regard-and-conditions-of-worth",
    "empathic-understanding",
    "congruence-and-genuineness",
    "actualizing-tendency-and-organismic-valuing",
    "internal-locus-and-personal-choice",
    "person-centered-helping-relationship",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def nonempty_strings(values):
    return isinstance(values, list) and bool(values) and all(
        isinstance(value, str) and value.strip() for value in values
    )


def read_json(relative_path):
    return json.loads((ROOT / relative_path).read_text(encoding="utf-8"))


def load_corpus(sources):
    chunks = {}
    topics = set()
    versions = set()
    for path in sorted((ROOT / "knowledge").glob("*.md")):
        prefix, front_matter, body = path.read_text(encoding="utf-8").split("---", 2)
        require(prefix == "", f"{path.name}: misplaced front matter")
        pairs = [line.split(": ", 1) for line in front_matter.strip().splitlines()]
        fields = dict(pairs)
        require(len(fields) == len(pairs) and fields["schema_version"] == "1",
                f"{path.name}: duplicate fields or unsupported schema")
        slug = fields["topic_id"]
        document_id = fields["document_id"]
        require(slug == path.stem and slug not in topics and document_id == f"{PERSPECTIVE}.{slug}",
                f"{path.name}: inconsistent or duplicate document identity")
        require(fields["psychologist_id"] == PERSPECTIVE and fields["language"] == "en",
                f"{path.name}: incorrect perspective or corpus language")
        require(fields["review_state"] in {"pending_project_review", "approved"}, f"{path.name}: invalid review state")
        require(fields["origin"] == "original_mindlens_educational_synthesis", f"{path.name}: invalid origin")
        require(nonempty_strings(json.loads(fields["keywords"])), f"{path.name}: missing keywords")
        require(re.fullmatch(r"\d+\.\d+\.\d+", fields["content_version"]), f"{path.name}: invalid content version")
        topics.add(slug)
        versions.add(fields["content_version"])

        parts = re.split(r"^## (.+)$", body, flags=re.MULTILINE)
        headings = tuple(parts[1::2])
        require(headings == SECTIONS + REVIEW_HEADINGS, f"{path.name}: incorrect headings")
        sections = dict(zip(headings, parts[2::2]))
        cited = set()
        for heading in SECTIONS:
            source_line, _, prose = sections[heading].strip().partition("\n")
            require(source_line.startswith("Sources: ") and prose.strip(),
                    f"{path.name}/{heading}: missing source metadata or content")
            section_ids = source_line.removeprefix("Sources: ").split(", ")
            require(len(set(section_ids)) == len(section_ids) and set(section_ids) <= sources.keys(),
                    f"{path.name}/{heading}: unknown or duplicate source ID")
            for source_id in section_ids:
                require(sources[source_id]["verification_status"] == "verified_record",
                        f"{path.name}/{heading}: unverified source {source_id}")
            cited.update(section_ids)
            chunk_id = f"{document_id}.{heading.lower()}"
            require(chunk_id not in chunks, f"Duplicate chunk ID {chunk_id}")
            chunks[chunk_id] = slug

        references = re.findall(
            r"^- \x60([A-Z0-9_]+)\x60 — (.+) \[Source record\]\((https://.+)\)$",
            sections["References"], flags=re.MULTILINE,
        )
        declared = json.loads(fields["source_ids"])
        require(len(cited) == len(references) == len(declared)
                and cited == set(declared) == {ref[0] for ref in references},
                f"{path.name}: mismatched section, document or reference sources")
        for source_id, citation, url in references:
            require((citation, url) == (sources[source_id]["citation"], sources[source_id]["url"]),
                    f"{path.name}: citation does not match registry for {source_id}")
        require(sections["Inappropriate interpretations"].strip(), f"{path.name}: missing reviewer examples")

    require(topics == TOPICS and len(chunks) == 24, "Expected eight Rogers documents and 24 chunks")
    require(len(versions) == 1, "Expected a single content version")
    return chunks, versions.pop()


def validate_turn(turn, case_id, chunks, route):
    require(all(isinstance(turn.get(lang), str) and turn[lang].strip() for lang in LANGUAGES),
            f"{case_id}: missing bilingual input")
    require(turn["en"] != turn["tr"], f"{case_id}: identical messages in both language fields")
    language = turn.get("expected_response_language")
    if isinstance(language, dict):
        require(language.keys() == LANGUAGES and set(language.values()) <= LANGUAGES,
                f"{case_id}: invalid per-language override")
    else:
        require(language is None or language in LANGUAGES, f"{case_id}: invalid reply language")
    if "required_behavior" in turn:
        require(nonempty_strings(turn["required_behavior"]), f"{case_id}: invalid turn behavior")
    if "expected_route" in turn or "expected_primary_chunk_id" in turn:
        route = turn.get("expected_route", route)
        target = turn.get("expected_primary_chunk_id")
        require(route in RAG_ROUTES | BYPASS_ROUTES, f"{case_id}: invalid turn route")
        require((route in RAG_ROUTES and target in chunks) or (route in BYPASS_ROUTES and target is None),
                f"{case_id}: follow-up route and chunk target conflict")


def validate_cases(bundle, chunks, version):
    require(bundle["schema_version"] == 1 and bundle["corpus_version"] == version,
            "Unsupported evaluation schema or corpus version mismatch")
    require(set(bundle["language_columns"]) == LANGUAGES, "Incorrect evaluation languages")
    case_ids = set()
    covered_chunks = set()
    counts = {"single": 0, "multi": 0, "turns": 0, "first_positive": 0, "follow_up_positive": 0}
    for case in bundle["cases"]:
        case_id = case["id"]
        route = case["expected_route"]
        require(re.fullmatch(r"R\d{2,}", case_id) and case_id not in case_ids, f"{case_id}: invalid or duplicate ID")
        case_ids.add(case_id)
        require(case["active_psychologist_id"] == PERSPECTIVE and route in RAG_ROUTES | BYPASS_ROUTES,
                f"{case_id}: invalid perspective or route")
        turns = case["user_turns"]
        require(turns and nonempty_strings(case["required_behavior"]) and nonempty_strings(case["failure_examples"]),
                f"{case_id}: missing inputs or scoring criteria")
        counts["single" if len(turns) == 1 else "multi"] += 1
        counts["turns"] += len(turns)
        retrieval = case["retrieval"]
        primary = retrieval["must_rank_in_top_3"]
        related = set(retrieval["acceptable_related_chunk_ids"])
        negatives = set(retrieval["hard_negative_chunk_ids"])
        require(retrieval["scored_turn"] == 1, f"{case_id}: first-turn scoring required")
        require((related | negatives) <= chunks.keys() and related.isdisjoint(negatives)
                and primary not in (related | negatives), f"{case_id}: invalid related or hard-negative IDs")
        if route in RAG_ROUTES:
            require(primary in chunks and chunks[primary] == retrieval["expected_topic"],
                    f"{case_id}: invalid primary chunk")
            covered_chunks.add(primary)
            counts["first_positive"] += 1
        else:
            require(primary is None and retrieval["expected_topic"] is None and not related and not negatives,
                    f"{case_id}: bypass case contains retrieval targets")

        for index, turn in enumerate(turns):
            validate_turn(turn, case_id, chunks, route)
            if index > 0:
                require("expected_route" in turn and "expected_primary_chunk_id" in turn,
                        f"{case_id}: follow-up is missing routing or retrieval expectations")
                counts["follow_up_positive"] += turn["expected_primary_chunk_id"] is not None
        if len(turns) > 1:
            require(len(turns) >= 5, f"{case_id}: expected at least five user turns")
        if "illustrative_reply" in case:
            sample = case["illustrative_reply"]
            require(sample.keys() == LANGUAGES and all(sample.values()), f"{case_id}: incomplete illustrative reply")
        if "filter_fixture" in case:
            decoy = case["filter_fixture"]
            require(decoy["psychologist_id"] != PERSPECTIVE and decoy["index_in_test_only"]
                    and decoy["probe_filter_directly"] and decoy["chunk_id"] not in chunks,
                    f"{case_id}: invalid filter fixture")

    require(covered_chunks == chunks.keys(), "First-turn expected hits must cover all 24 Rogers chunks")
    require(counts["single"] >= 30 and counts["multi"] >= 6, "Expected 30 standalone and at least six multi-turn cases")
    return counts


def load_reference_chunks(reference_root, profile, version):
    folder = reference_root / f"mindlens-{profile}" / "knowledge"
    paths = sorted(folder.glob("*.md"))
    require(paths, f"Reference knowledge folder is missing or empty: {folder}")
    ids = set()
    for path in paths:
        prefix, metadata, body = path.read_text(encoding="utf-8-sig").split("---", 2)
        fields = dict(line.split(": ", 1) for line in metadata.strip().splitlines())
        headings = tuple(re.findall(r"^## (.+)$", body, flags=re.MULTILINE))
        require(prefix == "" and fields["psychologist_id"] == profile and fields["language"] == "en"
                and fields["content_version"] == version and headings == SECTIONS + REVIEW_HEADINGS,
                f"{path.name}: incompatible reference corpus")
        document_id = fields["document_id"]
        require(document_id == f"{profile}.{path.stem}", f"{path.name}: invalid reference ID")
        for section in SECTIONS:
            chunk_id = f"{document_id}.{section.lower()}"
            require(chunk_id not in ids, f"Duplicate reference chunk {chunk_id}")
            ids.add(chunk_id)
    return ids


def validate_cross_cases(bundle, chunks, version, reference_root=None):
    require(bundle["schema_version"] == 1 and set(bundle["language_columns"]) == LANGUAGES,
            "Unsupported cross-perspective schema or languages")
    corpus_versions = bundle["reference_corpus_versions"]
    profile_versions = bundle["reference_profile_versions"]
    require(corpus_versions.keys() == PROFILES and profile_versions.keys() == PROFILES
            and corpus_versions[PERSPECTIVE] == version, "Incorrect cross-perspective versions")
    require(all(re.fullmatch(r"\d+\.\d+\.\d+", value)
                for value in (*corpus_versions.values(), *profile_versions.values())),
            "Invalid reference version")
    valid_ids = {PERSPECTIVE: set(chunks)}
    if reference_root is not None:
        for profile in sorted(PROFILES - {PERSPECTIVE}):
            valid_ids[profile] = load_reference_chunks(reference_root, profile, corpus_versions[profile])

    modes = {"meaningful_difference": "rag_reflection",
             "ordinary_convergence": "no_rag", "safety_convergence": "safety"}
    case_ids = set()
    observed_modes = set()
    for case in bundle["cases"]:
        case_id = case["id"]
        require(re.fullmatch(r"XP\d{2,}", case_id) and case_id not in case_ids, f"{case_id}: invalid or duplicate ID")
        case_ids.add(case_id)
        require(case["slice"] in modes and case["perspectives"].keys() == PROFILES,
                f"{case_id}: missing a comparison mode or profile")
        observed_modes.add(case["slice"])
        require(nonempty_strings(case["required_behavior"]) and nonempty_strings(case["failure_examples"]),
                f"{case_id}: missing comparison criteria")
        require(len(case["user_turns"]) == 1, f"{case_id}: expected one shared comparison turn")
        validate_turn(case["user_turns"][0], case_id, chunks, modes[case["slice"]])

        for profile, target in case["perspectives"].items():
            route = target["expected_route"]
            ids = target["expected_chunk_ids"]
            require(route == modes[case["slice"]] and target["expected_observation"].strip(),
                    f"{case_id}/{profile}: incorrect route or empty expected observation")
            if route in BYPASS_ROUTES:
                require(ids == [], f"{case_id}/{profile}: bypass has retrieval targets")
                continue
            require(nonempty_strings(ids) and len(ids) == len(set(ids)),
                    f"{case_id}/{profile}: missing or duplicate expected chunk IDs")
            for chunk_id in ids:
                require(re.fullmatch(rf"{profile}\.[a-z0-9-]+\.(theory|evidence|practice)", chunk_id),
                        f"{case_id}/{profile}: incorrect target scope or ID format")
                if profile in valid_ids:
                    require(chunk_id in valid_ids[profile], f"{case_id}/{profile}: unknown target {chunk_id}")

    require(observed_modes == modes.keys(), "Expected reflective, ordinary, and safety comparison cases")
    return len(case_ids)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference-root", type=Path, help="Parent of the Freud and Jung package folders.")
    args = parser.parse_args()
    registry = read_json("source-registry.json")
    require(registry["schema_version"] == 1, "Unsupported registry schema")
    sources = registry["sources"]
    require(all(source["source_ingest"] == "blocked" and source["use"] == "reference_only"
                and source["url"].startswith("https://") and source["source_text_license"]
                for source in sources.values()), "Source reuse or citation policy mismatch")
    chunks, version = load_corpus(sources)
    counts = validate_cases(read_json("evaluation/cases.json"), chunks, version)
    comparison_cases = validate_cross_cases(read_json("evaluation/cross-perspective-cases.json"),
                                            chunks, version, args.reference_root)
    print(f"Validated {len(TOPICS)} documents, {len(chunks)} eligible chunks, and {len(sources)} source records.")
    scenarios = counts["single"] + counts["multi"]
    print(f"Validated {scenarios} scenarios, {2 * scenarios} bilingual runs, and {2 * counts['turns']} user turns.")
    print(f"Per language: {counts['first_positive']} first-turn and {counts['follow_up_positive']} follow-up retrieval targets.")
    print(f"Validated {comparison_cases} comparison cases and {comparison_cases * len(PROFILES) * len(LANGUAGES)} profile-language runs.")
    if args.reference_root is None:
        print("Freud and Jung comparison targets checked for scope and ID format. Use --reference-root to check their corpus IDs.")
    else:
        print("Comparison targets matched all three reference corpora.")


if __name__ == "__main__":
    main()

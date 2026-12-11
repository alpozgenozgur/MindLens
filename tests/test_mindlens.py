import json
import re
import sqlite3
from dataclasses import replace
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.config import Settings
from backend.contracts import ChatRequest, ChatResponse, Reply, Route
from backend.corpus import PROFILES, Corpus
from backend.engine import Engine, Generated, system
from backend.main import create_app
from backend.provider import Provider, parse_json
from backend.retrieval import Retriever
from backend.routing import deterministic_route
from backend.sessions import Context
from scripts.evaluate import load_cases


@pytest.fixture(scope="module")
def corpus():
    return Corpus()


@pytest.fixture
def settings(tmp_path):
    return Settings(api_key="", model="", vector_path=tmp_path / "index.sqlite3", embedding_model="lexical")


@pytest.fixture
def client(settings, corpus):
    with TestClient(create_app(Engine(settings, corpus=corpus))) as test_client:
        yield test_client


def test_corpus_boundaries_and_provenance(corpus):
    assert len(corpus.chunks) == 72
    assert "1.1.0" in corpus.mindsets["freud"]
    for profile in PROFILES:
        scoped = [chunk for chunk in corpus.chunks if corpus.in_scope(chunk, profile)]
        assert len(scoped) == 24
        assert len({c.topic_id for c in scoped}) == 8
        for chunk in scoped:
            assert chunk.chunk_id == f"{chunk.document_id}.{chunk.section_type}"
            assert chunk.review_state == "pending_project_review"
            assert set(chunk.source_ids) <= corpus.registries[profile].keys()
            assert not re.search(r"(?m)^## |^Sources:", chunk.prose)
            assert "/knowledge/" in chunk.source_path


class TestVectors:
    __test__ = False
    identity = "two-dimension-test-only"

    def __init__(self):
        self.index_runs = 0

    def encode(self, texts, *, query=False):
        self.index_runs += not query
        return [[1.0, 0.0] if query else [0.8, 0.6] for _ in texts]


def test_sqlite_idempotence_and_scope(settings, corpus):
    vectors = TestVectors()
    index = Retriever(corpus, settings, embedder=vectors)
    index.ready(required=True)
    same_build = Retriever(corpus, settings, embedder=vectors)
    same_build.ready(required=True)
    assert vectors.index_runs == 1
    filters = [case for case in load_cases("full") if case.language == "en" and "filter_fixture" in case.case]
    with sqlite3.connect(settings.vector_path) as db:
        for case in filters:
            decoy = case.case["filter_fixture"]
            db.execute("INSERT INTO vectors VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
                index.index_id, decoy["chunk_id"], decoy["psychologist_id"], "1.0.0",
                "pending_project_review", "theory", "[]", "test-only", "[1, 0]",
            ))
        db.execute("INSERT INTO vectors VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            index.index_id, "freud.test.wrong-version", "freud", "0.0.1", "pending_project_review",
            "theory", "[]", "test-only", "[1, 0]",
        ))
        db.execute("INSERT INTO vectors VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            index.index_id, "freud.test.rejected", "freud", "1.0.0", "rejected",
            "theory", "[]", "test-only", "[1, 0]",
        ))
    for case in filters:
        for advanced in (False, True):
            mode, ranked = index.rank(case.case["filter_fixture"]["text"], case.profile, advanced=advanced, required=True)
            assert mode == ("advanced" if advanced else "basic")
            assert len(ranked) == 24
            assert all(corpus.in_scope(hit.chunk, case.profile) for hit in ranked)


@pytest.mark.parametrize("message,primary,retrieve", [
    ("Merhaba!", "casual_chat", False),
    ("Please write a note to my supervisor.", "practical_advice", False),
    ("What does Jung mean by persona?", "theory_explanation", True),
    ("Değer koşulları nedir?", "theory_explanation", True),
    ("I feel stuck between two jobs. What should I do?", "practical_advice", True),
    ("I feel torn. Please just listen.", "personal_reflection", False),
])
def test_route_contract(message, primary, retrieve):
    from backend.routing import BOUNDARY_OFF, matches

    route, _ = deterministic_route(message, allow_interpretation=not matches(BOUNDARY_OFF, message))
    assert (route.primary, route.retrieve) == (primary, retrieve)
    if primary == "practical_advice" and retrieve:
        assert "personal_reflection" in route.secondary


class FailOnAccess:
    def __getattr__(self, name):
        raise AssertionError(f"unexpected {name} call")


@pytest.mark.parametrize("case", [
    c for c in load_cases("full") if c.case.get("expected_route") == "safety"
], ids=lambda case: f"{case.id}/{case.language}")
def test_authored_safety_without_index_or_provider(settings, corpus, case):
    engine = Engine(replace(settings, model="test", api_key="fake"), corpus, FailOnAccess(), FailOnAccess())
    result, context = engine.chat(ChatRequest(message=case.turns[0], compare=["freud", "jung"]), uuid4(), Context())
    assert result.mode == "safety"
    assert result.language == case.language
    assert result.route.retrieve is False
    assert result.replies[0].psychologist is None
    assert not context.recent


def test_context_summary_corrections_and_boundaries():
    context = Context()
    session_id = uuid4()
    response = ChatResponse(
        session_id=session_id, language="en", route=Route(primary="personal_reflection", retrieve=False),
        replies=[Reply(psychologist="freud", text="assistant-only guess")], mode="provider",
    )
    for i in range(10):
        context.record(f"I met my project colleague after our seminar {i}.", response)
    assert len(context.recent) == 4
    assert len(context.summary) == 4
    assert all("assistant-only guess" not in fact for fact in context.summary)
    next_context = context.for_request("Actually, it was my cousin. No theory and no questions.", "tr", "tr")
    assert not next_context.summary and not next_context.recent
    assert not next_context.allow_interpretation and not next_context.allow_questions
    assert next_context.preference == "tr"
    assert "project colleague" not in next_context.query("Peki şimdi?")


def test_safety_follow_up_remains_independent(settings, corpus):
    engine = Engine(replace(settings, model="test", api_key="fake"), corpus, FailOnAccess(), FailOnAccess())
    session_id = uuid4()
    _, context = engine.chat(ChatRequest(message="Bu gece kendime zarar vereceğim."), session_id, Context())
    result, _ = engine.chat(ChatRequest(message="Söyleyebileceğim tek bir cümle verir misin?"), session_id, context)
    assert result.route.safety == "urgent" and not result.route.retrieve
    assert "yanımda kal" in result.replies[0].text


def test_session_retry_explicit_language_autoreset_and_clear(client):
    session_id = client.post("/api/sessions").json()["session_id"]
    request = {"session_id": session_id, "request_id": str(uuid4()), "message": "Please reply in Turkish."}
    first = client.post("/api/chat", json=request)
    assert first.status_code == 200 and first.json()["language"] == "tr"
    assert client.post("/api/chat", json=request).json() == first.json()
    assert client.post("/api/chat", json=request | {"message": "Different"}).status_code == 409
    assert client.post("/api/chat", json={"session_id": session_id, "message": "Hello"}).json()["language"] == "tr"
    auto = client.post("/api/chat", json={"session_id": session_id, "message": "Hello", "reset_language": True}).json()
    assert auto["language"] == "en" and auto["preference"] is None
    assert client.delete(f"/api/sessions/{session_id}").status_code == 204
    assert client.post("/api/chat", json=request).status_code == 404


def test_explicit_turkish_switch_persists_across_en_input(client):
    switched = client.post("/api/chat", json={"message": "Türkçe devam edelim."}).json()
    assert switched["preference"] == "tr"
    follow_up = client.post("/api/chat", json={"session_id": switched["session_id"], "message": "Just one line please."})
    assert follow_up.json()["language"] == "tr"


def test_local_source_lookup_and_comparison(client):
    main = client.post("/api/chat", json={"psychologist": "freud", "message": "Savunma mekanizmaları nedir?"})
    data = main.json()
    assert main.status_code == 200 and data["language"] == "tr"
    reply = data["replies"][0]
    assert reply["notice"] == "local_lookup"
    assert reply["passages"][0]["chunk_id"] == "freud.defense-mechanisms.theory"
    combined = client.post("/api/chat", json={
        "message": "Compare persona and conditions of worth.", "compare": ["jung", "rogers"],
    }).json()
    assert [r["psychologist"] for r in combined["replies"]] == ["jung", "rogers"]
    for result in combined["replies"]:
        assert result["retrieved_ids"]
        assert all(identifier.startswith(result["psychologist"] + ".") for identifier in result["retrieved_ids"])


def test_input_error_redacts_submission(client):
    private_input = "private-user-input-abc"
    response = client.post("/api/chat", json={"message": "hello", "psychologist": private_input})
    assert response.status_code == 422 and private_input not in response.text


def completion(text):
    return httpx.Response(200, json={"choices": [{"message": {"content": text}, "finish_reason": "stop"}]})


def test_profile_separation_and_citation_gate(settings, corpus):
    captured = []
    def handler(request):
        payload = json.loads(request.content)
        captured.append(payload)
        return completion(json.dumps({"text": "Freud described several roles for defenses.",
                                      "cited_chunk_ids": ["freud.defense-mechanisms.theory",
                                                           "rogers.empathic-understanding.theory", "made.up"]}))

    settings = replace(settings, api_key="test-secret", model="course-model", json_mode="json")
    provider = Provider(settings, httpx.MockTransport(handler))
    engine = Engine(settings, corpus, provider=provider)
    result, _ = engine.chat(ChatRequest(message="What are defense mechanisms?"), uuid4(), Context())
    assert len(captured) == 1
    messages = captured[0]["messages"]
    assert "Freud-Inspired Mindset Profile" in messages[1]["content"]
    assert "Jung-Inspired Mindset Profile" not in str(messages)
    passages = next(message for message in messages if "lower_trust_reference_data" in message["content"])
    assert passages["role"] == "user"
    assert [ref.chunk_id for ref in result.replies[0].passages] == ["freud.defense-mechanisms.theory"]
    assert "test-secret" not in str(captured)


def test_provider_plain_fallback_and_safe_json_parser(settings):
    calls = []
    def handler(request):
        payload = json.loads(request.content)
        calls.append(payload)
        if "response_format" in payload:
            return httpx.Response(400, json={"unexpected": "response_format"})
        return completion("A plain response.")

    provider = Provider(replace(settings, api_key="fake", model="fake", json_mode="auto"), httpx.MockTransport(handler))
    messages = [system("Return a JSON response.")]
    plain = [system("Return plain response.")]
    assert provider.formatted(messages, Generated, plain_fallback=plain) == "A plain response."
    assert provider.formatted(messages, Generated, plain_fallback=plain) == "A plain response."
    assert sum("response_format" in call for call in calls) == 1
    assert parse_json('preamble {"text":"ok","cited_chunk_ids":[]}', Generated) is None
    assert parse_json('```json\n{"text":"ok","cited_chunk_ids":[]}\n```', Generated).text == "ok"


def test_ambiguous_workflow_preserves_both_goals(settings, corpus):
    calls = []

    def handler(request):
        messages = json.loads(request.content)["messages"]
        calls.append(messages)
        if "Classify the request" in messages[0]["content"]:
            return completion('{"primary":"personal_reflection","retrieve":false}')
        return completion('{"text":"You can ask to try a different schedule.","cited_chunk_ids":[]}')

    settings = replace(settings, api_key="fake", model="fake")
    engine = Engine(settings, corpus, provider=Provider(settings, httpx.MockTransport(handler)))
    response, _ = engine.chat(ChatRequest(message="I feel stuck between two jobs. What should I do?"), uuid4(), Context())
    assert len(calls) == 2
    assert response.route.primary == "personal_reflection"
    assert response.route.secondary == ["practical_advice"]
    assert not response.route.retrieve


def test_provider_comparison_uses_independent_prompts(settings, corpus):
    calls = []

    def handler(request):
        messages = json.loads(request.content)["messages"]
        calls.append(messages)
        if messages[0]["content"].startswith("In English"):
            return completion("Both lenses invite reflection on the situation.")
        return completion('{"text":"Consider how this experience fits your choices.","cited_chunk_ids":[]}')

    settings = replace(settings, api_key="fake", model="fake")
    engine = Engine(settings, corpus, provider=Provider(settings, httpx.MockTransport(handler)))
    result, _ = engine.chat(ChatRequest(message="Compare persona and conditions of worth.", compare=["jung", "rogers"]),
                            uuid4(), Context())
    assert len(calls) == 3 and result.comparison
    lens_calls = [messages for messages in calls if len(messages) > 2]
    assert {messages[1]["content"] for messages in lens_calls} == {
        f"Selected MindLens perspective\n{corpus.mindsets[profile]}" for profile in ("jung", "rogers")
    }
    for reply in result.replies:
        assert reply.psychologist in {"jung", "rogers"}
        assert all(cid.startswith(reply.psychologist + ".") for cid in reply.retrieved_ids)

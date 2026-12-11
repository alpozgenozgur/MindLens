import hashlib
import threading
import time
from collections import OrderedDict, deque
from contextlib import contextmanager
from dataclasses import dataclass, field
from uuid import UUID, uuid4

from .contracts import ChatRequest, ChatResponse, Language, Psychologist, Safety
from .retrieval import words
from .routing import BOUNDARY_ON, CORRECTION, NO_QUESTIONS, QUESTIONS_OK, interpretation_boundary, matches


@dataclass
class Turn:
    user: str
    assistants: dict[Psychologist, str]


@dataclass
class Context:
    recent: deque[Turn] = field(default_factory=deque)
    summary: deque[str] = field(default_factory=lambda: deque(maxlen=4))
    before_correction: deque[str] = field(default_factory=lambda: deque(maxlen=4))
    language: Language | None = None
    preference: Language | None = None
    allow_interpretation: bool = True
    allow_questions: bool = True
    active_safety: Safety | None = None

    def for_request(self, text: str, preference: Language | None, language: Language) -> "Context":
        # Separate older user statements from current context. A correction
        # supersedes conflicting statements without erasing unrelated facts.
        correction = matches(CORRECTION, text)
        result = Context(
            recent=deque() if correction else self.recent.copy(),
            summary=deque(maxlen=4) if correction else self.summary.copy(),
            before_correction=self.before_correction.copy(),
            language=language,
            preference=preference,
            allow_interpretation=self.allow_interpretation,
            allow_questions=self.allow_questions,
            active_safety=self.active_safety,
        )
        if correction:
            result.before_correction.extend([*self.summary, *(turn.user[:450] for turn in self.recent)])
        if interpretation_boundary(text):
            result.allow_interpretation = False
        elif matches(BOUNDARY_ON, text):
            result.allow_interpretation = True
        if matches(NO_QUESTIONS, text):
            result.allow_questions = False
        elif matches(QUESTIONS_OK, text):
            result.allow_questions = True
        return result

    def record(self, text: str, response: ChatResponse) -> None:
        assistants = {
            reply.psychologist: reply.text[:900] for reply in response.replies
            if reply.psychologist and response.mode == "provider"
        }
        self.recent.append(Turn(text[:1000], assistants))
        if len(self.recent) > 4:
            old = self.recent.popleft()
            # Extractive summary with user attribution and no generated statements.
            if len(words(old.user)) >= 5:
                self.summary.append(old.user[:450])

    def query(self, text: str) -> str:
        if self.recent and (len(words(text)) <= 5 or matches(
            r"^(?:and (?:what|how)|what about (?:that|this|it)|peki (?:bu|su|bunun)|ya bu)\b", text
        )):
            return f"{self.recent[-1].user[:400]}\n{text}"
        return text


@dataclass
class Session:
    touched: float = field(default_factory=time.monotonic)
    users: int = 0
    lock: threading.Lock = field(default_factory=threading.Lock)
    context: Context = field(default_factory=Context)
    requests: OrderedDict[UUID, tuple[bytes, ChatResponse]] = field(default_factory=OrderedDict)

    def fingerprint(self, request: ChatRequest) -> bytes:
        return hashlib.sha256(request.model_dump_json(exclude={"session_id", "request_id"}).encode()).digest()


class MissingSession(Exception):
    pass


class Sessions:
    def __init__(self, ttl: int = 3600, limit: int = 128):
        self.ttl = ttl
        self.limit = limit
        self.items: OrderedDict[UUID, Session] = OrderedDict()
        self.lock = threading.Lock()

    def expire(self) -> None:
        now = time.monotonic()
        for session_id, session in list(self.items.items()):
            if not session.users and now - session.touched > self.ttl:
                del self.items[session_id]

    def create(self) -> UUID:
        with self.lock:
            self.expire()
            if len(self.items) >= self.limit:
                inactive = next((key for key, session in self.items.items() if not session.users), None)
                if inactive is None:
                    raise OverflowError("All chat sessions are busy.")
                del self.items[inactive]
            session_id = uuid4()
            self.items[session_id] = Session()
            return session_id

    @contextmanager
    def open(self, session_id: UUID):
        with self.lock:
            self.expire()
            session = self.items.get(session_id)
            if session is None:
                raise MissingSession
            session.users += 1
        try:
            with session.lock:
                with self.lock:
                    if self.items.get(session_id) is not session:
                        raise MissingSession
                yield session
        finally:
            with self.lock:
                session.users -= 1
                session.touched = time.monotonic()
                if session_id in self.items:
                    self.items.move_to_end(session_id)

    def clear(self, session_id: UUID) -> None:
        # Remove immediately. In-flight replies can finish but cannot repopulate the store.
        with self.lock:
            self.items.pop(session_id, None)

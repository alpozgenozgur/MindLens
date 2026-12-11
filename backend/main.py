from uuid import UUID

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .config import ROOT, Settings
from .contracts import ChatRequest, ChatResponse
from .corpus import PROFILES
from .engine import Engine
from .provider import ProviderError
from .sessions import MissingSession, Sessions


def create_app(engine: Engine | None = None, sessions: Sessions | None = None) -> FastAPI:
    engine = engine or Engine(Settings())
    sessions = sessions or Sessions()
    app = FastAPI(title="MindLens", version="1.0.0")
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request: Request, exc: RequestValidationError):
        fields = sorted({".".join(map(str, item["loc"])) for item in exc.errors()})
        return JSONResponse(status_code=422, content={"detail": f"Invalid request fields: {', '.join(fields)}"})

    @app.get("/api/status")
    def status():
        return {"provider_configured": engine.settings.provider_configured,
                "embedding_model": engine.settings.embedding_model, "review": "local_review",
                "profiles": [{"id": key, "name": name, "profile_version": version, "corpus_version": corpus}
                             for key, (name, version, corpus) in PROFILES.items()]}

    def new_session() -> UUID:
        try:
            return sessions.create()
        except OverflowError as exc:
            raise HTTPException(503, str(exc)) from None

    @app.post("/api/sessions", status_code=201)
    def create_session():
        return {"session_id": new_session()}

    @app.delete("/api/sessions/{session_id}", status_code=204)
    def clear_session(session_id: UUID):
        sessions.clear(session_id)
        return Response(status_code=204)

    @app.post("/api/chat", response_model=ChatResponse)
    def chat(request: ChatRequest):
        session_id = request.session_id or new_session()
        try:
            with sessions.open(session_id) as session:
                request_id = request.request_id
                fingerprint = session.fingerprint(request)
                if request_id and request_id in session.requests:
                    old, response = session.requests[request_id]
                    if fingerprint != old:
                        raise HTTPException(409, "This request ID belongs to a different message.")
                    return response
                response, context = engine.chat(request, session_id, session.context)
                session.context = context
                if request_id:
                    session.requests[request_id] = (fingerprint, response)
                    if len(session.requests) > 8:
                        session.requests.popitem(last=False)
                return response
        except MissingSession:
            raise HTTPException(404, "This chat has expired. Clear the chat to start a new session.") from None
        except ProviderError as exc:
            raise HTTPException(503, str(exc)) from None

    built_frontend = ROOT / "frontend" / "dist"
    if built_frontend.is_dir():
        app.mount("/", StaticFiles(directory=built_frontend, html=True), name="mindlens")
    return app


app = create_app()

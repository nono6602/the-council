from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Literal
from urllib.parse import quote

from fastapi import FastAPI, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import AppSettings, get_settings
from .orchestrator import (
    CouncilConflict,
    CouncilError,
    CouncilInputError,
    CouncilNotFound,
    CouncilService,
    ProviderUnavailable,
)
from .providers import (
    JSONParseError,
    ProviderConnectionRequired,
    ProviderError,
    ProviderNotConfigured,
)
from .schemas import (
    ActionRequest,
    CreateSessionRequest,
    ManualCompareRequest,
    PatchSessionRequest,
    PersonalizationProfile,
    ProviderTestRequest,
)

VERSION = "1.0.0"


def create_app(
    settings: AppSettings | None = None,
    service: CouncilService | None = None,
) -> FastAPI:
    resolved_settings = settings or get_settings()
    council = service or CouncilService(settings=resolved_settings)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        yield
        await council.shutdown()

    app = FastAPI(
        title="THE COUNCIL API",
        description=(
            "Local multi-agent expert evaluation system. Demo output is simulated; "
            "real provider calls require backend environment keys and user authorisation."
        ),
        version=VERSION,
        lifespan=lifespan,
    )
    app.state.council = council
    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Accept", "Authorization"],
        expose_headers=["Content-Disposition"],
        max_age=600,
    )

    @app.exception_handler(CouncilNotFound)
    async def not_found_handler(_request: Request, exc: CouncilNotFound):
        return JSONResponse(status_code=404, content={"detail": str(exc), "code": "not_found"})

    @app.exception_handler(CouncilInputError)
    async def input_handler(_request: Request, exc: CouncilInputError):
        return JSONResponse(
            status_code=422, content={"detail": str(exc), "code": "invalid_input"}
        )

    @app.exception_handler(CouncilConflict)
    async def conflict_handler(_request: Request, exc: CouncilConflict):
        return JSONResponse(status_code=409, content={"detail": str(exc), "code": "conflict"})

    @app.exception_handler(ProviderNotConfigured)
    async def not_configured_handler(_request: Request, exc: ProviderNotConfigured):
        return JSONResponse(
            status_code=503,
            content={"detail": str(exc), "code": "provider_not_configured"},
        )

    @app.exception_handler(ProviderConnectionRequired)
    async def connection_required_handler(
        _request: Request, exc: ProviderConnectionRequired
    ):
        return JSONResponse(
            status_code=503,
            content={"detail": str(exc), "code": "provider_not_connected"},
        )

    @app.exception_handler(ProviderUnavailable)
    async def unavailable_handler(_request: Request, exc: ProviderUnavailable):
        return JSONResponse(
            status_code=503,
            content={"detail": str(exc), "code": "provider_unavailable"},
        )

    @app.exception_handler(ProviderError)
    async def provider_handler(_request: Request, exc: ProviderError):
        return JSONResponse(
            status_code=502,
            content={"detail": str(exc), "code": "provider_error"},
        )

    @app.exception_handler(JSONParseError)
    async def json_handler(_request: Request, exc: JSONParseError):
        return JSONResponse(
            status_code=502,
            content={"detail": str(exc), "code": "invalid_provider_json"},
        )

    @app.exception_handler(CouncilError)
    async def council_handler(_request: Request, exc: CouncilError):
        return JSONResponse(status_code=500, content={"detail": str(exc), "code": "council_error"})

    @app.get("/health")
    async def health():
        return {"status": "ok", "version": VERSION, "service": "THE COUNCIL"}

    @app.get("/api/health")
    async def api_health():
        return {"status": "ok", "version": VERSION, "service": "THE COUNCIL"}

    @app.get("/api/settings")
    async def settings():
        return await council.settings_payload()

    @app.post("/api/providers/test")
    async def test_provider(payload: ProviderTestRequest):
        return await council.test_provider(payload.provider, payload.model)

    @app.get("/api/preferences")
    async def get_preferences():
        return council.get_preferences()

    @app.put("/api/preferences")
    async def put_preferences(profile: PersonalizationProfile):
        return council.put_preferences(profile)

    @app.get("/api/demo-cases")
    async def demo_cases():
        from .demo_data import DEMO_CASES

        return DEMO_CASES

    @app.post("/api/manual/compare")
    async def manual_compare(payload: ManualCompareRequest):
        return council.compare_manual(payload)

    @app.post("/api/sessions", status_code=201)
    async def create_session(payload: CreateSessionRequest):
        return await council.start_session(payload)

    @app.get("/api/sessions")
    async def list_sessions():
        return {"items": council.list_sessions()}

    @app.delete("/api/sessions")
    async def clear_sessions():
        return await council.delete_all_sessions()

    @app.get("/api/sessions/{session_id}")
    async def get_session(session_id: str):
        return council.get_session(session_id)

    @app.post("/api/sessions/{session_id}/save")
    async def save_session(session_id: str):
        return await council.save_session(session_id)

    @app.get("/api/sessions/{session_id}/compare-models")
    async def compare_models(session_id: str):
        return council.compare_models(session_id)

    @app.patch("/api/sessions/{session_id}")
    async def patch_session(session_id: str, payload: PatchSessionRequest):
        return await council.patch_session(session_id, payload)

    @app.delete("/api/sessions/{session_id}", status_code=204)
    async def delete_session(session_id: str):
        await council.delete_session(session_id)
        return Response(status_code=204)

    @app.post("/api/sessions/{session_id}/actions")
    async def session_action(session_id: str, payload: ActionRequest):
        return await council.handle_action(session_id, payload)

    @app.get("/api/sessions/{session_id}/export")
    async def export_session(
        session_id: str,
        format: Literal["md"] = Query(default="md"),
    ):
        _ = format
        markdown = council.export_markdown(session_id)
        session = council.get_session(session_id)
        safe_title = "".join(
            character
            if character.isascii() and (character.isalnum() or character in {"-", "_"})
            else "-"
            for character in session.get("title", "council-report")
        ).strip("-")[:60] or "council-report"
        encoded_title = quote(f"the-council-{session.get('title', 'council-report')}.md", safe="")
        return Response(
            content=markdown,
            media_type="text/markdown; charset=utf-8",
            headers={
                "Content-Disposition": (
                    f'attachment; filename="the-council-{safe_title}.md"; '
                    f"filename*=UTF-8''{encoded_title}"
                )
            },
        )

    return app


app = create_app()

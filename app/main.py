from __future__ import annotations

from fastapi import FastAPI, Header, HTTPException, Query, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
import uvicorn

from app.config import Settings, load_settings
from app.logger import configure_logging
from app.metrics import record_http_request
from app.models import EventIn, VerifyRequest
from app.service import LoggingService
from app.storage import EventStore


def build_service(settings: Settings) -> LoggingService:
    store = EventStore(
        events_path=settings.events_path,
        batch_directory=settings.batch_directory,
    )
    return LoggingService(settings=settings, store=store)


def create_app(
    settings: Settings | None = None,
    service: LoggingService | None = None,
) -> FastAPI:
    settings = settings or load_settings()
    configure_logging(settings.log_level)
    service = service or build_service(settings)

    app = FastAPI(title="Decentralized Logging Service")

    def require_api_key(x_api_key: str) -> None:
        if x_api_key != settings.api_key:
            raise HTTPException(status_code=401, detail="Invalid API key")

    @app.get("/health")
    def health() -> dict:
        payload = service.health_payload()
        record_http_request("/health", "success")
        return payload

    @app.get("/state")
    def state() -> dict:
        payload = service.state_payload()
        record_http_request("/state", "success")
        return payload

    @app.get("/streams")
    def streams() -> list[dict]:
        payload = service.list_streams()
        record_http_request("/streams", "success")
        return payload

    @app.post("/events")
    def create_event(event: EventIn, x_api_key: str = Header(default="")) -> dict:
        require_api_key(x_api_key)
        payload = service.ingest_event(event.model_dump())
        record_http_request("/events", "success")
        return payload

    @app.get("/events")
    def list_events(
        limit: int = Query(default=settings.default_query_limit, ge=1),
        stream: str | None = Query(default=None),
        level: str | None = Query(default=None),
    ) -> list[dict]:
        safe_limit = min(limit, settings.max_query_limit)
        payload = service.list_events(limit=safe_limit, stream=stream, level=level)
        record_http_request("/events", "success")
        return payload

    @app.get("/events/{event_id}")
    def get_event(event_id: str) -> dict:
        try:
            payload = service.get_event(event_id)
        except LookupError as exc:
            record_http_request("/events/{event_id}", "not_found")
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        record_http_request("/events/{event_id}", "success")
        return payload

    @app.post("/batches/seal")
    def seal_batch(
        max_events: int = Query(default=10, ge=1),
        x_api_key: str = Header(default=""),
    ) -> dict:
        require_api_key(x_api_key)
        try:
            payload = service.seal_batch(max_events=max_events)
        except (LookupError, ValueError) as exc:
            record_http_request("/batches/seal", "error")
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        record_http_request("/batches/seal", "success")
        return payload

    @app.get("/batches")
    def list_batches() -> list[dict]:
        payload = service.list_batches()
        record_http_request("/batches", "success")
        return payload

    @app.get("/batches/{batch_id}")
    def get_batch(batch_id: str) -> dict:
        try:
            payload = service.get_batch(batch_id)
        except LookupError as exc:
            record_http_request("/batches/{batch_id}", "not_found")
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        record_http_request("/batches/{batch_id}", "success")
        return payload

    @app.get("/proofs/{event_id}")
    def get_proof(event_id: str) -> dict:
        try:
            payload = service.get_proof(event_id)
        except LookupError as exc:
            record_http_request("/proofs/{event_id}", "not_found")
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        record_http_request("/proofs/{event_id}", "success")
        return payload

    @app.post("/verify")
    def verify(request: VerifyRequest) -> dict:
        payload = service.verify(
            event_hash=request.event_hash,
            leaf_index=request.leaf_index,
            proof=request.proof,
            merkle_root_hash=request.merkle_root,
        )
        record_http_request("/verify", "success")
        return payload

    @app.get("/metrics")
    def metrics() -> Response:
        record_http_request("/metrics", "success")
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    return app


def main() -> int:
    settings = load_settings()
    configure_logging(settings.log_level)
    app = create_app(settings=settings)
    uvicorn.run(app, host=settings.api_host, port=settings.api_port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

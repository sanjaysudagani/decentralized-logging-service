from __future__ import annotations

from prometheus_client import Counter, Gauge, Histogram

HTTP_REQUESTS_TOTAL = Counter(
    "decentralized_logging_service_http_requests_total",
    "HTTP requests handled by endpoint and result.",
    ["endpoint", "result"],
)
EVENTS_INGESTED_TOTAL = Counter(
    "decentralized_logging_service_events_ingested_total",
    "Events accepted by stream and level.",
    ["stream", "level"],
)
BATCHES_CREATED_TOTAL = Counter(
    "decentralized_logging_service_batches_created_total",
    "Number of Merkle batches created.",
)
EVENTS_STORED_GAUGE = Gauge(
    "decentralized_logging_service_events_stored",
    "Total events currently stored.",
)
UNSEALED_EVENTS_GAUGE = Gauge(
    "decentralized_logging_service_unsealed_events",
    "Events not yet included in a sealed batch.",
)
STREAM_EVENTS_GAUGE = Gauge(
    "decentralized_logging_service_stream_events",
    "Events stored per stream.",
    ["stream"],
)
SEAL_DURATION_SECONDS = Histogram(
    "decentralized_logging_service_seal_duration_seconds",
    "Duration of batch sealing operations.",
)


def record_http_request(endpoint: str, result: str) -> None:
    HTTP_REQUESTS_TOTAL.labels(endpoint=endpoint, result=result).inc()


def record_event_ingest(stream: str, level: str) -> None:
    EVENTS_INGESTED_TOTAL.labels(stream=stream, level=level).inc()


def record_batch_created() -> None:
    BATCHES_CREATED_TOTAL.inc()


def update_counts(
    *, total_events: int, unsealed_events: int, stream_counts: dict[str, int]
) -> None:
    EVENTS_STORED_GAUGE.set(total_events)
    UNSEALED_EVENTS_GAUGE.set(unsealed_events)
    for stream, count in stream_counts.items():
        STREAM_EVENTS_GAUGE.labels(stream=stream).set(count)

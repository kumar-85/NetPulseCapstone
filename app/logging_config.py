import logging

import structlog
from structlog.stdlib import ProcessorFormatter

SENSITIVE_FIELDS = frozenset(
    {"password", "token", "api_key", "authorization", "secret"}
)


def redact_sensitive_fields(
    logger: object,
    method_name: str,
    event_dict: dict[str, object],
) -> dict[str, object]:
    for key in event_dict:
        if isinstance(key, str) and key.casefold() in SENSITIVE_FIELDS:
            event_dict[key] = "***"
    return event_dict


def configure_logging() -> None:
    timestamp_processor = structlog.processors.TimeStamper(
        fmt="iso",
        utc=True,
        key="timestamp",
    )
    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        timestamp_processor,
    ]
    structlog.configure(
        processors=[
            *shared_processors,
            ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    app_logger = logging.getLogger("app")
    app_logger.setLevel(logging.INFO)
    app_logger.propagate = False

    handler = next(
        (
            existing_handler
            for existing_handler in app_logger.handlers
            if getattr(existing_handler, "_netpulse_json_handler", False)
        ),
        None,
    )
    if handler is None:
        handler = logging.StreamHandler()
        handler._netpulse_json_handler = True
        app_logger.addHandler(handler)

    handler.setLevel(logging.INFO)
    handler.setFormatter(
        ProcessorFormatter(
            foreign_pre_chain=[
                structlog.contextvars.merge_contextvars,
                structlog.processors.add_log_level,
                timestamp_processor,
                structlog.stdlib.ExtraAdder(),
            ],
            processors=[
                ProcessorFormatter.remove_processors_meta,
                redact_sensitive_fields,
                structlog.processors.JSONRenderer(),
            ],
        )
    )
import io
import json
import logging

import structlog
from structlog.stdlib import BoundLogger, ProcessorFormatter

from app.logging_config import redact_sensitive_fields


def test_redaction_masks_sensitive_fields_and_preserves_safe_fields() -> None:
    output = io.StringIO()
    handler = logging.StreamHandler(output)
    handler.setFormatter(
        ProcessorFormatter(
            processors=[
                ProcessorFormatter.remove_processors_meta,
                redact_sensitive_fields,
                structlog.processors.JSONRenderer(),
            ],
            foreign_pre_chain=[],
        )
    )
    stdlib_logger = logging.Logger("redaction-test", level=logging.INFO)
    stdlib_logger.addHandler(handler)
    logger = structlog.wrap_logger(
        stdlib_logger,
        processors=[
            structlog.processors.add_log_level,
            ProcessorFormatter.wrap_for_formatter,
        ],
        wrapper_class=BoundLogger,
    )

    logger.info(
        "redaction_demo",
        Password="FAKE-PASSWORD",
        ToKeN="DEMO-DO-NOT-USE",
        API_KEY="FAKE-API-KEY",
        Authorization="FAKE-AUTHORIZATION",
        SeCrEt="FAKE-SECRET",
        device_id="RTR-TEST",
    )

    json_output = output.getvalue().strip()
    rendered = json.loads(json_output)

    assert all(
        value not in json_output
        for value in (
            "FAKE-PASSWORD",
            "DEMO-DO-NOT-USE",
            "FAKE-API-KEY",
            "FAKE-AUTHORIZATION",
            "FAKE-SECRET",
        )
    )
    assert rendered["Password"] == "***"
    assert rendered["ToKeN"] == "***"
    assert rendered["API_KEY"] == "***"
    assert rendered["Authorization"] == "***"
    assert rendered["SeCrEt"] == "***"
    assert rendered["device_id"] == "RTR-TEST"
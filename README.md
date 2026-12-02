# NetPulse

Install the dependencies in the project virtual environment:

```bash
pip install -r requirements.txt
```

Start the API from the project root:

```bash
uvicorn app.main:app --reload
```

Device and alert data are stored in the local SQLite database `netpulse.db` and survive API process restarts. The app creates the tables at startup; the database file and its SQLite sidecars are ignored by Git.

Uvicorn is the ASGI server that runs FastAPI, the ASGI application. ASGI supports async endpoints such as the simulated probe. In this small lab, the probe performs a synchronous SQLAlchemy lookup before awaiting its simulated I/O wait; that lookup can briefly block the event loop. A production service should move synchronous database work to a sync route/threadpool or use an async database driver. Unlike ASGI, the older WSGI interface is synchronous and does not natively support awaiting async endpoints.

Structured logging redacts exact sensitive field names (`password`, `token`, `api_key`, `authorization`, and `secret`) as a last-resort safety net. Developers must still avoid logging complete request bodies, personal data, or nested sensitive structures.

## Tracing a device request

The HTTP middleware accepts a safe `X-Request-ID` (1-64 ASCII letters, digits, underscores, or hyphens), generates one when absent or invalid, binds it to structlog context, and returns it in the response header. The `request_id` correlates events from one HTTP request; `device_id` identifies a persisted NetPulse device and can appear across many requests.

Application events are JSON with common fields `event`, `level`, `timestamp`, and `request_id`. Registration emits `device_registration_requested` in the route and `device_registered` after persistence. An online-to-offline PATCH emits `offline_alert_created` and `device_status_changed` in the same request context. A repeated offline PATCH emits neither transition event nor another alert. Every request emits one `request_completed` with the route-template path, method, status code, and duration. Handled missing/duplicate device errors are WARNING events; unexpected exceptions are ERROR events with a stack trace.

Example correlation check from Bash:

```bash
curl -i -X PATCH "http://127.0.0.1:8000/devices/RTR-201/status" \
	-H "Content-Type: application/json" \
	-H "X-Request-ID: lab-trace-201" \
	-d '{"status":"offline"}'
```

Search the JSON output for `"request_id":"lab-trace-201"` to follow that request across its events. Never log request bodies, credentials, personal data, raw query strings, or nested sensitive objects; redaction is only a final safety net.

## Request tracing

Run the ASGI application from the project root with:

```bash
python -m uvicorn app.main:app --reload
```

Each HTTP request receives a `request_id`: a safe `X-Request-ID` value is reused, otherwise the middleware generates one. The ID is returned in the response header and included in structured application events. `request_id` correlates one HTTP request across log events; `device_id` identifies a NetPulse device and can appear on multiple requests.

Application logs are JSON objects. Common fields include `event`, `level`, `timestamp`, and `request_id`; device events also include `device_id`, while `request_completed` includes `method`, route-template `path`, `status_code`, and `duration_ms`. INFO records successful registration, status changes, alerts, and request completion. WARNING records handled domain errors such as missing or duplicate devices. ERROR records unexpected exceptions with a stack trace.

Log event metadata only: do not log request bodies, credentials, tokens, personal data, raw query strings, or nested objects that could contain secrets. Field-name redaction is only a final safety net; exception messages and stack traces must also be kept free of secrets.
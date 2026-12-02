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
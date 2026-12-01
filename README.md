# NetPulse API

A small FastAPI modular monolith with route, service, repository, and event responsibilities. It includes a device summary and a simulated asynchronous probe.

Devices and alerts share an in-memory repository. Both are cleared when the server restarts; probes are simulated and do not contact real devices.

Run the API from the project root:

```bash
python -m uvicorn app.main:app --reload
```

API documentation is available at `http://127.0.0.1:8000/docs`.

Run tests with `pytest`.

## Python Runtime

Uvicorn is the ASGI server and FastAPI is the ASGI application. ASGI supports async endpoints such as the simulated probe. Probe existence checks use a synchronous dependency, which FastAPI runs in its worker pool; synchronous SQLAlchemy lookups therefore do not block the async event loop. This differs from the older synchronous WSGI request/response interface.
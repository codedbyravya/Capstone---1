# NetPulse API

A small FastAPI modular monolith with route, service, repository, and event responsibilities. It includes a device summary and a simulated asynchronous probe.

Devices and alerts share an in-memory repository. Both are cleared when the server restarts; probes are simulated and do not contact real devices.

Run the API from the project root:

```bash
uvicorn app.main:app --reload
```

API documentation is available at `http://127.0.0.1:8000/docs`.

Run tests with `pytest`.
import json, logging, time, traceback
from flask import Flask, Response, g, jsonify, request
from werkzeug.exceptions import HTTPException
from opentelemetry import trace
from opentelemetry.instrumentation.flask import FlaskInstrumentor
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import ConsoleSpanExporter, SimpleSpanProcessor
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

provider = TracerProvider()
provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
trace.set_tracer_provider(provider)

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("api")
app = Flask(__name__)
FlaskInstrumentor().instrument_app(app)

REQUESTS = Counter("http_requests_total", "Request count", ["method", "path", "status"])
LATENCY = Histogram("http_request_duration_seconds", "Response time", ["path"])
tasks, next_id = {}, 1


def trace_id():
    return format(trace.get_current_span().get_span_context().trace_id, "032x")


@app.before_request
def start_timer():
    g.start = time.perf_counter()


@app.after_request
def observe(response):
    duration = time.perf_counter() - g.start
    path = request.url_rule.rule if request.url_rule else "unknown"
    REQUESTS.labels(request.method, path, response.status_code).inc()
    LATENCY.labels(path).observe(duration)
    log.info(json.dumps({
        "level": "ERROR" if response.status_code >= 400 else "INFO",
        "method": request.method, "path": request.path,
        "status": response.status_code,
        "duration_ms": round(duration * 1000, 2),
        "trace_id": trace_id()
    }))
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-store"
    response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    return response


@app.errorhandler(Exception)
def handle_error(error):
    if isinstance(error, HTTPException):
        return error
    log.error(json.dumps({
        "level": "ERROR", "path": request.path,
        "error": repr(error), "traceback": traceback.format_exc(),
        "trace_id": trace_id()
    }))
    return jsonify(error="internal server error"), 500


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.get("/tasks")
def list_tasks():
    return jsonify(list(tasks.values()))


@app.post("/tasks")
def create_task():
    global next_id
    data = request.get_json(silent=True)
    title = data.get("title") if isinstance(data, dict) else None
    if not isinstance(title, str) or not title.strip():
        return jsonify(error="title is required"), 400
    task = {"id": next_id, "title": title.strip(), "done": False}
    tasks[next_id] = task
    next_id += 1
    return jsonify(task), 201


@app.delete("/tasks/<int:task_id>")
def delete_task(task_id):
    if tasks.pop(task_id, None) is None:
        return jsonify(error="not found"), 404
    return "", 204


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), content_type=CONTENT_TYPE_LATEST)


@app.get("/openapi.json")
def openapi():
    def responses(*codes):
        return {"responses": {
            str(code): {"description": "HTTP " + str(code)} for code in codes
        }}

    body = {"required": True, "content": {"application/json": {"schema": {
        "type": "object", "required": ["title"],
        "properties": {"title": {"type": "string", "example": "demo"}}
    }}}}
    task_id = {"name": "task_id", "in": "path", "required": True,
               "schema": {"type": "integer"}}

    return jsonify(
        openapi="3.0.0",
        info={"title": "Tasks API", "version": "1.0"},
        paths={
            "/health": {"get": responses(200)},
            "/metrics": {"get": responses(200)},
            "/tasks": {
                "get": responses(200),
                "post": {**responses(201, 400), "requestBody": body}
            },
            "/tasks/{task_id}": {
                "delete": {**responses(204, 404), "parameters": [task_id]}
            }
        }
    )

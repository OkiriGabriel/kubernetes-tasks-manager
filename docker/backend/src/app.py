import logging
from datetime import date, datetime

from flask import Flask, jsonify, request
from flask.json.provider import DefaultJSONProvider
from flask_cors import CORS
from prometheus_flask_exporter import PrometheusMetrics
from psycopg import Error as PsycopgError

from cache import get_cached_tasks, invalidate_tasks, set_cached_tasks
from config import Config
from db import get_cursor, ping_db

config = Config()

logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL, logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger(__name__)


class ISOJSONProvider(DefaultJSONProvider):
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        if isinstance(obj, date):
            return obj.isoformat()
        return super().default(obj)


app = Flask(__name__)
app.json = ISOJSONProvider(app)
CORS(app)
metrics = PrometheusMetrics(app, defaults_prefix="task_manager")
metrics.info("task_manager_app", "Kubernetes Task Manager API", version="1.0.0")


def serialize_task(task):
    data = dict(task)
    for key, value in data.items():
        if isinstance(value, datetime):
            data[key] = value.isoformat()
    return data


def parse_task_text(data):
    if not data or "text" not in data:
        return None, (jsonify({"error": "Task text is required"}), 400)
    if not isinstance(data["text"], str):
        return None, (jsonify({"error": "Task text must be a string"}), 400)
    text = data["text"].strip()
    if not text:
        return None, (jsonify({"error": "Task text cannot be empty"}), 400)
    if len(text) > config.MAX_TASK_LENGTH:
        return None, (
            jsonify(
                {
                    "error": f"Task text cannot exceed {config.MAX_TASK_LENGTH} characters"
                }
            ),
            400,
        )
    return text, None


def parse_completed(value):
    if isinstance(value, bool):
        return value, None
    if isinstance(value, str) and value.lower() in {"true", "false"}:
        return value.lower() == "true", None
    return None, (jsonify({"error": "completed must be a boolean"}), 400)


@app.route("/api/live", methods=["GET"])
@metrics.do_not_track()
def live():
    """Liveness: process is up. Does not depend on PostgreSQL."""
    return jsonify({"status": "alive"}), 200


@app.route("/api/health", methods=["GET"])
@app.route("/api/ready", methods=["GET"])
def health():
    """Readiness: API can serve traffic if the database is reachable."""
    try:
        ping_db()
        return jsonify({"status": "healthy", "database": "connected"}), 200
    except Exception as exc:
        logger.error("Readiness check failed: %s", exc)
        return jsonify({"status": "unhealthy", "database": "disconnected"}), 503


@app.route("/api/tasks", methods=["GET"])
def get_tasks():
    cached = get_cached_tasks()
    if cached is not None:
        return jsonify({"tasks": cached, "cached": True}), 200

    try:
        with get_cursor() as cursor:
            cursor.execute(
                """
                SELECT id, text, completed, created_at, updated_at
                FROM tasks
                ORDER BY created_at DESC
                """
            )
            tasks = [serialize_task(task) for task in cursor.fetchall()]
        set_cached_tasks(tasks)
        return jsonify({"tasks": tasks, "cached": False}), 200
    except PsycopgError as exc:
        logger.error("Error fetching tasks: %s", exc)
        return jsonify({"error": "Failed to fetch tasks"}), 500


@app.route("/api/tasks", methods=["POST"])
def create_task():
    data = request.get_json(silent=True)
    text, error = parse_task_text(data)
    if error:
        return error

    completed = False
    if "completed" in data:
        completed, error = parse_completed(data["completed"])
        if error:
            return error

    try:
        with get_cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO tasks (text, completed)
                VALUES (%s, %s)
                RETURNING id, text, completed, created_at, updated_at
                """,
                (text, completed),
            )
            task = serialize_task(cursor.fetchone())
        invalidate_tasks()
        return jsonify({"task": task}), 201
    except PsycopgError as exc:
        logger.error("Error creating task: %s", exc)
        return jsonify({"error": "Failed to create task"}), 500


@app.route("/api/tasks/<int:task_id>", methods=["GET"])
def get_task(task_id):
    try:
        with get_cursor() as cursor:
            cursor.execute(
                """
                SELECT id, text, completed, created_at, updated_at
                FROM tasks
                WHERE id = %s
                """,
                (task_id,),
            )
            task = cursor.fetchone()
        if not task:
            return jsonify({"error": "Task not found"}), 404
        return jsonify({"task": serialize_task(task)}), 200
    except PsycopgError as exc:
        logger.error("Error fetching task %s: %s", task_id, exc)
        return jsonify({"error": "Failed to fetch task"}), 500


@app.route("/api/tasks/<int:task_id>", methods=["PUT"])
def update_task(task_id):
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "No data provided"}), 400

    updates = []
    values = []

    if "text" in data:
        text, error = parse_task_text(data)
        if error:
            return error
        updates.append("text = %s")
        values.append(text)

    if "completed" in data:
        completed, error = parse_completed(data["completed"])
        if error:
            return error
        updates.append("completed = %s")
        values.append(completed)

    if not updates:
        return jsonify({"error": "No valid fields to update"}), 400

    updates.append("updated_at = CURRENT_TIMESTAMP")
    values.append(task_id)

    try:
        with get_cursor() as cursor:
            cursor.execute(
                f"""
                UPDATE tasks
                SET {', '.join(updates)}
                WHERE id = %s
                RETURNING id, text, completed, created_at, updated_at
                """,
                values,
            )
            task = cursor.fetchone()
        if not task:
            return jsonify({"error": "Task not found"}), 404
        invalidate_tasks()
        return jsonify({"task": serialize_task(task)}), 200
    except PsycopgError as exc:
        logger.error("Error updating task %s: %s", task_id, exc)
        return jsonify({"error": "Failed to update task"}), 500


@app.route("/api/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    try:
        with get_cursor() as cursor:
            cursor.execute(
                "DELETE FROM tasks WHERE id = %s RETURNING id",
                (task_id,),
            )
            deleted = cursor.fetchone()
        if not deleted:
            return jsonify({"error": "Task not found"}), 404
        invalidate_tasks()
        return jsonify({"message": "Task deleted successfully"}), 200
    except PsycopgError as exc:
        logger.error("Error deleting task %s: %s", task_id, exc)
        return jsonify({"error": "Failed to delete task"}), 500


@app.errorhandler(404)
def not_found(_error):
    return jsonify({"error": "Endpoint not found"}), 404


@app.errorhandler(405)
def method_not_allowed(_error):
    return jsonify({"error": "Method not allowed"}), 405


@app.errorhandler(500)
def internal_error(_error):
    return jsonify({"error": "Internal server error"}), 500


if __name__ == "__main__":
    from db import init_db, init_pool, wait_for_db

    wait_for_db()
    init_pool()
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=False)

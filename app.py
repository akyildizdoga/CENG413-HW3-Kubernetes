"""CENG413 HW-3: Kubernetes-ready Flask application.

The application is stateless and stores its visit counter in Redis.
Configuration comes from environment variables.
Redis credentials are provided through a Kubernetes Secret.
"""

import os
import socket
from pathlib import Path

import redis
from flask import Flask, jsonify, request

app = Flask(__name__)

GREETING = os.environ.get("APP_GREETING", "Hello")
REDIS_HOST = os.environ.get("REDIS_HOST", "cache")
REDIS_PORT = int(os.environ.get("REDIS_PORT", "6379"))
REDIS_PASSWORD = os.environ.get("REDIS_PASSWORD")

_redis = None


def get_redis():
    """Create and reuse the Redis client."""
    global _redis

    if _redis is None:
        _redis = redis.Redis(
            host=REDIS_HOST,
            port=REDIS_PORT,
            password=REDIS_PASSWORD,
            socket_connect_timeout=2,
            socket_timeout=2,
        )

    return _redis


@app.get("/health")
def health():
    """Liveness probe: check that the application is running."""
    return jsonify(status="ok")


@app.get("/ready")
def ready():
    """Readiness probe: check that Redis is available."""

    # Allows a controlled readiness failure experiment.
    if Path("/tmp/disable-readiness").exists():
        return jsonify(status="not found"), 404

    try:
        if get_redis().ping():
            return jsonify(status="ready")
    except redis.exceptions.RedisError:
        pass

    return jsonify(status="not ready"), 503


@app.get("/greet")
def greet():
    name = request.args.get("name", "world")
    return jsonify(message=f"{GREETING}, {name}!")


@app.get("/visit")
def visit():
    """Store the visit counter in Redis, never on local disk."""
    try:
        client = get_redis()
        return jsonify(
            visits=int(client.incr("visits")),
            storage="redis",
        )
    except redis.exceptions.RedisError:
        return jsonify(error="Redis unavailable"), 503


@app.get("/whoami")
def whoami():
    return jsonify(hostname=socket.gethostname())


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
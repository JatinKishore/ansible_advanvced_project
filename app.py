import os
import socket
from urllib.parse import unquote, urlparse
import pymysql
from flask import Flask, jsonify

app = Flask(__name__)


def get_db_config():
    database_url = os.environ.get("DATABASE_URL")
    if database_url:
        parsed_url = urlparse(database_url)
        database = unquote(parsed_url.path.lstrip("/"))
        if parsed_url.scheme not in ("mysql", "mysql+pymysql"):
            raise ValueError("DATABASE_URL must use mysql:// or mysql+pymysql://")
        if not parsed_url.hostname or not database:
            raise ValueError("DATABASE_URL must include a host and database name")

        return {
            "host": parsed_url.hostname,
            "port": parsed_url.port or 3306,
            "user": unquote(parsed_url.username or ""),
            "password": unquote(parsed_url.password or ""),
            "database": database,
            "cursorclass": pymysql.cursors.DictCursor,
        }

    return {
        "host": os.environ.get("DB_HOST", "db-node"),
        "port": int(os.environ.get("DB_PORT", "3306")),
        "user": os.environ.get("DB_USER", "bob"),
        "password": os.environ.get("DB_PASSWORD", "12345"),
        "database": os.environ.get("DB_NAME", "mydatabase"),
        "cursorclass": pymysql.cursors.DictCursor,
    }


DB_CONFIG = get_db_config()


def get_db_connection():
    return pymysql.connect(**DB_CONFIG)


@app.route("/")
def index():
    hostname = socket.gethostname()
    return jsonify({
        "status": "running",
        "served_by": hostname,
        "endpoints": ["/", "/health", "/employees"],
    })


@app.route("/health")
def health():
    try:
        conn = get_db_connection()
        conn.close()
        return jsonify({"status": "healthy", "database": "connected"}), 200
    except Exception as exc:
        return jsonify({"status": "unhealthy", "error": str(exc)}), 500


@app.route("/employees")
def employees():
    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute("SELECT id, name, position FROM employees")
            rows = cursor.fetchall()
        conn.close()
        return jsonify({
            "served_by": socket.gethostname(),
            "employees": rows,
        }), 200
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Photo Booth - Servidor Flask
Recibe fotos desde el celular y las imprime en la XP-58
"""

import os
import sys
import uuid
import queue
import socket
import logging
import threading
from flask import Flask, request, jsonify, send_from_directory

import config
import error_codes
import image_processor
import thermal_bridge

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Flask app
# ---------------------------------------------------------------------------
if getattr(sys, 'frozen', False):
    # Ejecutable PyInstaller: static/ se extrae a sys._MEIPASS (temp dir)
    _STATIC_DIR = os.path.join(sys._MEIPASS, 'static')
else:
    _STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static')

app = Flask(__name__, static_folder=_STATIC_DIR, static_url_path='/static')

# ---------------------------------------------------------------------------
# Estado de jobs (en memoria)
# { job_id: { "status": str, "error_code": str|None } }
# status: received -> processing -> printing -> done | error
# ---------------------------------------------------------------------------
_jobs: dict = {}
_print_queue: queue.Queue = queue.Queue()
_last_image_bytes: bytes | None = None


# ---------------------------------------------------------------------------
# Worker thread (1 job a la vez)
# ---------------------------------------------------------------------------
def _worker():
    while True:
        job_id, image_bytes = _print_queue.get()
        try:
            _jobs[job_id]["status"] = "processing"
            logger.info(f"[{job_id}] Procesando imagen...")

            escpos_data = image_processor.process(image_bytes)

            _jobs[job_id]["status"] = "printing"
            logger.info(f"[{job_id}] Enviando a impresora...")

            if not thermal_bridge.is_available():
                _jobs[job_id] = {"status": "error", "error_code": "E001"}
                logger.error(f"[{job_id}] Impresora no disponible")
                continue

            thermal_bridge.print_photo_ticket(escpos_data)
            _jobs[job_id] = {"status": "done", "error_code": None}
            logger.info(f"[{job_id}] Listo!")

        except MemoryError:
            _jobs[job_id] = {"status": "error", "error_code": "E003"}
            logger.error(f"[{job_id}] Imagen muy grande")
        except ValueError as e:
            _jobs[job_id] = {"status": "error", "error_code": "E004"}
            logger.error(f"[{job_id}] Formato invalido: {e}")
        except Exception as e:
            err_msg = str(e).lower()
            if "impresion" in err_msg or "printer" in err_msg or "win32" in err_msg:
                _jobs[job_id] = {"status": "error", "error_code": "E002"}
            else:
                _jobs[job_id] = {"status": "error", "error_code": "E005"}
            logger.error(f"[{job_id}] Error: {e}")
        finally:
            _print_queue.task_done()


_worker_thread = threading.Thread(target=_worker, daemon=True)
_worker_thread.start()


# ---------------------------------------------------------------------------
# Rutas
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return send_from_directory(_STATIC_DIR, "index.html")


@app.route("/api/print", methods=["POST"])
def api_print():
    """Recibe la foto y encola el job de impresion."""
    if "photo" not in request.files:
        return jsonify({"error": "E007", "message": error_codes.get_message("E007")}), 400

    file = request.files["photo"]

    if file.content_length and file.content_length > config.MAX_IMAGE_SIZE:
        return jsonify({"error": "E003", "message": error_codes.get_message("E003")}), 413

    image_bytes = file.read()

    if len(image_bytes) == 0:
        return jsonify({"error": "E007", "message": error_codes.get_message("E007")}), 400

    if len(image_bytes) > config.MAX_IMAGE_SIZE:
        return jsonify({"error": "E003", "message": error_codes.get_message("E003")}), 413

    # Validacion basica de formato (magic bytes)
    if not _is_valid_image(image_bytes):
        return jsonify({"error": "E004", "message": error_codes.get_message("E004")}), 415

    global _last_image_bytes
    _last_image_bytes = image_bytes

    job_id = str(uuid.uuid4())[:8]
    _jobs[job_id] = {"status": "received", "error_code": None}
    _print_queue.put((job_id, image_bytes))

    logger.info(f"[{job_id}] Job encolado ({len(image_bytes)} bytes)")
    return jsonify({"job_id": job_id}), 202


@app.route("/api/status/<job_id>")
def api_status(job_id):
    """Estado del job para polling desde el celular."""
    job = _jobs.get(job_id)
    if job is None:
        return jsonify({"error": "not_found"}), 404

    response = {"status": job["status"]}
    if job["error_code"]:
        response["error_code"] = job["error_code"]
        response["message"] = error_codes.get_message(job["error_code"])

    return jsonify(response)


@app.route("/api/health")
def api_health():
    """Estado de la impresora e IP del server."""
    printer_ok = thermal_bridge.is_available()
    local_ip = _get_local_ip()
    return jsonify({
        "printer": "ok" if printer_ok else "unavailable",
        "printer_name": config.PRINTER_NAME,
        "server": f"http://{local_ip}:{config.PORT}",
    })


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _is_valid_image(data: bytes) -> bool:
    """Chequeo rapido de magic bytes para JPEG y PNG."""
    return (
        data[:2] == b'\xff\xd8' or  # JPEG
        data[:8] == b'\x89PNG\r\n\x1a\n'  # PNG
    )


def _get_local_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def enqueue_reprint() -> str | None:
    """Re-encola la última imagen recibida. Devuelve job_id o None si no hay."""
    if _last_image_bytes is None:
        return None
    job_id = str(uuid.uuid4())[:8]
    _jobs[job_id] = {"status": "received", "error_code": None}
    _print_queue.put((job_id, _last_image_bytes))
    logger.info(f"[{job_id}] Reprint job encolado")
    return job_id


def start_flask_thread():
    """Arranca Flask en un thread daemon (no bloquea el hilo principal)."""
    t = threading.Thread(
        target=lambda: app.run(host=config.HOST, port=config.PORT, debug=False, threaded=True),
        daemon=True,
    )
    t.start()


def main():
    start_flask_thread()
    from gui import PhotoBoothWindow
    PhotoBoothWindow(
        get_jobs=lambda: _jobs,
        enqueue_reprint=enqueue_reprint,
        has_last_image=lambda: _last_image_bytes is not None,
    ).run()


if __name__ == "__main__":
    main()

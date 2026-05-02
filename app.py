from __future__ import annotations

import cgi
import json
import os
import shutil
from datetime import datetime
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from src.pipeline import BillProcessingPipeline


BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
OUTPUT_DIR = DATA_DIR / "outputs"
TEMPLATE_PATH = (
    Path(os.environ["BILL_TEMPLATE_PATH"])
    if os.environ.get("BILL_TEMPLATE_PATH")
    else DATA_DIR / "uploads" / "20260430164243361543_Copy of Pranay HOME E-Bill Analysis.xlsx"
)

pipeline = BillProcessingPipeline(
    template_path=TEMPLATE_PATH,
    upload_dir=UPLOAD_DIR,
    output_dir=OUTPUT_DIR,
)


class AppHandler(SimpleHTTPRequestHandler):
    pipeline = pipeline

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC_DIR), **kwargs)

    def _send_json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _save_uploaded_file(self, field_item, target_dir: Path) -> Path:
        original_name = Path(field_item.filename or "upload.bin").name
        stamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
        target_path = target_dir / f"{stamp}_{original_name}"
        with target_path.open("wb") as handle:
            shutil.copyfileobj(field_item.file, handle)
        return target_path

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path == "/api/health":
            self._send_json(
                {
                    "status": "ok",
                    "templateExists": TEMPLATE_PATH.exists(),
                    "timestamp": datetime.utcnow().isoformat(),
                }
            )
            return
        if parsed.path == "/api/download":
            params = parse_qs(parsed.query)
            file_name = params.get("file", [""])[0]
            target = OUTPUT_DIR / Path(file_name).name
            if not target.exists():
                self._send_json({"error": "File not found"}, status=404)
                return
            self.send_response(HTTPStatus.OK)
            self.send_header(
                "Content-Type",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            self.send_header("Content-Length", str(target.stat().st_size))
            self.send_header("Content-Disposition", f'attachment; filename="{target.name}"')
            self.end_headers()
            with target.open("rb") as handle:
                shutil.copyfileobj(handle, self.wfile)
            return
        super().do_GET()

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path != "/api/process":
            self._send_json({"error": "Not found"}, status=404)
            return

        try:
            form = cgi.FieldStorage(
                fp=self.rfile,
                headers=self.headers,
                environ={
                    "REQUEST_METHOD": "POST",
                    "CONTENT_TYPE": self.headers.get("Content-Type", ""),
                },
            )

            bill_file = form["bill"] if "bill" in form else None
            if bill_file is None or not getattr(bill_file, "filename", ""):
                self._send_json({"error": "Bill file is required"}, status=400)
                return

            uploaded_bill_path = self._save_uploaded_file(bill_file, UPLOAD_DIR)

            result = self.pipeline.process(uploaded_bill_path)
            self._send_json(result)
        except FileNotFoundError as exc:
            self._send_json({"error": str(exc)}, status=404)
        except Exception as exc:  # noqa: BLE001
            self._send_json({"error": str(exc)}, status=500)


def main() -> None:
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", 8000), AppHandler)
    print("Server running on http://127.0.0.1:8000")
    server.serve_forever()


try:
    from starlette.applications import Starlette
    from starlette.responses import FileResponse, JSONResponse
    from starlette.routing import Mount, Route
    from starlette.staticfiles import StaticFiles

    async def health(_request):
        return JSONResponse(
            {
                "status": "ok",
                "templateExists": TEMPLATE_PATH.exists(),
                "timestamp": datetime.utcnow().isoformat(),
            }
        )

    async def process_bill(request):
        form = await request.form()
        bill_file = form.get("bill")
        if bill_file is None or not getattr(bill_file, "filename", ""):
            return JSONResponse({"error": "Bill file is required"}, status_code=400)

        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        original_name = Path(bill_file.filename or "upload.bin").name
        stamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
        uploaded_bill_path = UPLOAD_DIR / f"{stamp}_{original_name}"

        with uploaded_bill_path.open("wb") as handle:
            while True:
                chunk = await bill_file.read(1024 * 1024)
                if not chunk:
                    break
                handle.write(chunk)

        try:
            return JSONResponse(pipeline.process(uploaded_bill_path))
        except FileNotFoundError as exc:
            return JSONResponse({"error": str(exc)}, status_code=404)
        except Exception as exc:  # noqa: BLE001
            return JSONResponse({"error": str(exc)}, status_code=500)

    async def download(request):
        file_name = request.query_params.get("file", "")
        target = OUTPUT_DIR / Path(file_name).name
        if not target.exists():
            return JSONResponse({"error": "File not found"}, status_code=404)
        return FileResponse(
            target,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            filename=target.name,
        )

    app = Starlette(
        routes=[
            Route("/api/health", health, methods=["GET"]),
            Route("/api/process", process_bill, methods=["POST"]),
            Route("/api/download", download, methods=["GET"]),
            Mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static"),
        ]
    )
except ImportError:
    app = None


if __name__ == "__main__":
    main()

# Solar Bill Automation Demo

This project is a local demo for the Energybae AI intern task:

- Upload an electricity bill
- Extract key bill fields
- Fill the provided Excel template without overwriting formulas
- Download the completed workbook

## Stack

- Frontend: static HTML, CSS, JavaScript
- Backend: Python standard library HTTP server
- Excel automation: `openpyxl`
- Document parsing: `pypdf` for text-based PDFs
- ML layer: lightweight bill classifier and field normalizer

## Run

```powershell
python app.py
```

Then open [http://localhost:8000](http://localhost:8000).

If you run with Uvicorn/Starlette, use:

```powershell
uvicorn app:app --host 127.0.0.1 --port 8000
```

This project uses `starlette.routing.Route`, not `@app.route(...)`.

If you see an error coming from `site-packages\frontend\server.py`, your
environment has the wrong `fitz` package installed. Fix it with:

```powershell
pip uninstall -y fitz frontend
pip install --upgrade PyMuPDF
```

The Excel template is loaded from `data/uploads` by default. To use another
template, set:

```powershell
$env:BILL_TEMPLATE_PATH="C:\path\to\Copy of Pranay HOME E-Bill Analysis.xlsx"
```

## Notes

- In this offline environment there is no OCR engine installed, so image extraction is implemented through a provider interface and a sample/demo parser.
- PDF text extraction works when the PDF contains selectable text.
- The workbook writer only updates input cells and preserves the existing solar formulas.

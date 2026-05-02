from __future__ import annotations

from pathlib import Path

from src.extractors import BillTypeClassifier, DocumentReader, MSEDCLFieldExtractor
from src.workbook_writer import WorkbookWriter


class BillProcessingPipeline:
    def __init__(self, template_path: Path, upload_dir: Path, output_dir: Path) -> None:
        self.template_path = template_path
        self.upload_dir = upload_dir
        self.output_dir = output_dir
        self.reader = DocumentReader()
        self.classifier = BillTypeClassifier()
        self.extractor = MSEDCLFieldExtractor()
        self.writer = WorkbookWriter(template_path, output_dir)

    def process(self, source_path: Path, template_override: Path | None = None) -> dict:
        if not source_path.exists():
            raise FileNotFoundError(f"Input file not found: {source_path}")
        active_template = self.template_path
        if not active_template.exists():
            raise FileNotFoundError(f"Template not found: {active_template}")

        document = self.reader.read(source_path)
        bill_type = self.classifier.predict(document.raw_text, source_path.name)
        extracted = self.extractor.extract(document)
        output_path = self.writer.write(extracted, source_path, active_template)

        return {
            "billType": bill_type,
            "extracted": extracted,
            "outputFile": output_path.name,
            "downloadUrl": f"/api/download?file={output_path.name}",
            "templateUsed": active_template.name,
        }

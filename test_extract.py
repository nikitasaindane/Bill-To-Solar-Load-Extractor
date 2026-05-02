from pathlib import Path
from pprint import pprint

from src.extractors import BillDocument, MSEDCLFieldExtractor


def show(name: str) -> None:
    extractor = MSEDCLFieldExtractor()
    document = BillDocument(
        source_path=Path(name),
        raw_text="",
        mime_hint="image/jpeg",
    )
    print(f"\n{name}")
    pprint(extractor.extract(document))


show("20260502113808918701_1st bill.jpeg")
show("20260502114351051884_2nd bill.jpeg")

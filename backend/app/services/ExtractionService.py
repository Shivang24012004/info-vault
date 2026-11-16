import indra_ocr
from mdclense.parser import MarkdownParser

parser = MarkdownParser()


def extract_document(file_path: str):
    converter = indra_ocr.load(
        mode="auto",
        threads=1
    )

    for page_number, page in converter.convert(file_path):
        markdown_text = page.markdown or page.text or ""

        yield {
            "page_number": page_number + 1,
            "text": parser.parse(markdown_text).strip()
        }
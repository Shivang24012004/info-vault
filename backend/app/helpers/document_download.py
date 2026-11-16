import os
import tempfile
import uuid
from pathlib import Path
from urllib.parse import urlparse

import httpx
from dotenv import load_dotenv

load_dotenv()

FILE_DOWNLOAD_PATH = os.getenv("FILE_DOWNLOAD_PATH", "").strip()


def _extension_from_uri(source_uri: str) -> str:
    path = urlparse(source_uri).path
    suffix = Path(path).suffix
    if suffix and len(suffix) <= 10:
        return suffix
    return ".bin"


def _resolve_download_dir() -> Path | None:
    if not FILE_DOWNLOAD_PATH:
        return None
    download_dir = Path(FILE_DOWNLOAD_PATH).expanduser().resolve()
    download_dir.mkdir(parents=True, exist_ok=True)
    return download_dir


def download_document_file(source_uri: str) -> str:
    """
    Download the document bytes from `source_uri`.

    Uses `FILE_DOWNLOAD_PATH` when set; otherwise falls back to the system temp dir.
    Returns the absolute path to the downloaded file. Caller must delete it.
    """
    if not source_uri:
        raise ValueError("source_uri is required to download the document")

    if os.path.isfile(source_uri):
        return source_uri

    suffix = _extension_from_uri(source_uri)
    download_dir = _resolve_download_dir()
    if download_dir is not None:
        temp_path = str(download_dir / f"{uuid.uuid4().hex}{suffix}")
    else:
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
        temp_path = temp_file.name
        temp_file.close()

    try:
        with httpx.Client(timeout=120.0, follow_redirects=True) as client:
            with client.stream("GET", source_uri) as response:
                response.raise_for_status()
                with open(temp_path, "wb") as output:
                    for chunk in response.iter_bytes():
                        output.write(chunk)
    except Exception:
        if os.path.exists(temp_path):
            os.unlink(temp_path)
        raise

    return temp_path

from opensearchpy import OpenSearch
import os
from dotenv import load_dotenv

load_dotenv()

OPEN_SEARCH_HOST = os.getenv("OPENSEARCH_HOST", "localhost")
OPEN_SEARCH_PORT = int(os.getenv("OPENSEARCH_PORT", "9200"))
OPEN_SEARCH_USER = os.getenv("OPENSEARCH_USER", "admin")
OPEN_SEARCH_PASSWORD = os.getenv("OPENSEARCH_PASSWORD", "admin")

client = OpenSearch(
    hosts=[
        {
            "host": OPEN_SEARCH_HOST,
            "port": OPEN_SEARCH_PORT,
        }
    ],
    http_auth=(OPEN_SEARCH_USER, OPEN_SEARCH_PASSWORD),
    use_ssl=True,
    verify_certs=False,
    ssl_assert_hostname=False,
    ssl_show_warn=False,
    http_compress=True,
    timeout=30,
    max_retries=3,
    retry_on_timeout=True,
)

"""
Task 2: Fetch posts from a public REST API with timeouts, logging,
error handling and a graceful fallback.

Usage:
    python task2_api_client.py
    python task2_api_client.py --url https://jsonplaceholder.typicode.com/broken   # test the fallback
"""

import argparse
import json
import logging

import requests

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
API_URL = "https://jsonplaceholder.typicode.com/posts"
TIMEOUT_SECONDS = 10
NUM_POSTS = 5

FALLBACK_DOCUMENTS = [
    {
        "doc_id": -1,
        "title": "Fallback document 1",
        "content": "This is mock content used because the API request failed.",
        "word_count": 10,
    },
    {
        "doc_id": -2,
        "title": "Fallback document 2",
        "content": "Second mock document so downstream code can keep running.",
        "word_count": 9,
    },
]

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Transform
# ---------------------------------------------------------------------------
def transform_post(post):
    """Convert one raw API post into the clean document format."""
    return {
        "doc_id": post["id"],
        "title": post["title"].strip(),
        "content": post["body"].replace("\n", " ").strip(),
        "word_count": len(post["body"].split()),
    }


# ---------------------------------------------------------------------------
# Fetch with error handling
# ---------------------------------------------------------------------------
def fetch_posts(url=API_URL, limit=NUM_POSTS, timeout=TIMEOUT_SECONDS):
    """
    Fetch posts from the API and return the first `limit` as clean documents.
    On any failure, log a warning and return FALLBACK_DOCUMENTS instead.
    """
    logger.info("Starting GET request to %s (timeout=%ss)", url, timeout)

    try:
        response = requests.get(url, timeout=timeout)
        response.raise_for_status()          # raises HTTPError for 4xx / 5xx
        posts = response.json()              # raises ValueError if body isn't JSON

        documents = [transform_post(post) for post in posts[:limit]]
        logger.info("Request succeeded: status %s, %d documents parsed",
                    response.status_code, len(documents))
        return documents

    except requests.exceptions.Timeout:
        logger.error("Request timed out after %s seconds", timeout)
    except requests.exceptions.ConnectionError:
        logger.error("Connection error: could not reach %s", url)
    except requests.exceptions.HTTPError as e:
        logger.error("HTTP error: %s", e)
    except requests.exceptions.RequestException as e:
        logger.error("Unexpected request error: %s", e)
    except (ValueError, KeyError, TypeError) as e:
        logger.error("Response had an unexpected format: %s", e)

    logger.warning("Using %d fallback documents instead", len(FALLBACK_DOCUMENTS))
    return FALLBACK_DOCUMENTS


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Fetch posts from a public API.")
    parser.add_argument("--url", default=API_URL, help="API endpoint to fetch from")
    args = parser.parse_args()

    documents = fetch_posts(url=args.url)
    print(json.dumps(documents, indent=2))


if __name__ == "__main__":
    main()

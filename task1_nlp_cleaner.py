"""
Task 1: Data cleaning and basic NLP preprocessing for helpdesk tickets.

Usage:
    python task1_nlp_cleaner.py
"""

import json
import re
from collections import Counter
from pathlib import Path

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
DATA_DIR = Path(__file__).parent / "data"
INPUT_FILE = DATA_DIR / "support_tickets.json"
OUTPUT_FILE = DATA_DIR / "cleaned_tickets.json"

STOP_WORDS = {
    "the", "is", "on", "and", "do", "i", "my", "to", "from", "or",
    "can", "how", "what", "after",
}

HTML_TAG_PATTERN = re.compile(r"<[^>]+>")       # matches things like <br>, <p>, </div>
NON_ALPHANUMERIC_PATTERN = re.compile(r"[^a-z0-9\s]")  # anything that isn't a-z, 0-9 or space


# ---------------------------------------------------------------------------
# 1. Data cleaning
# ---------------------------------------------------------------------------
def load_tickets(path):
    """Read the raw tickets from a JSON file and return a list of dicts."""
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def clean_query(query):
    """Remove HTML tags, then strip and collapse extra whitespace."""
    no_html = HTML_TAG_PATTERN.sub(" ", query)
    return " ".join(no_html.split())


def is_valid_query(query):
    """A query is valid if it is a string with at least one non-space character."""
    return isinstance(query, str) and query.strip() != ""


def clean_tickets(tickets):
    """
    - Remove duplicate tickets by ticket_id (keep the first occurrence).
    - Drop tickets whose query is None, empty, or whitespace only.
    - Strip whitespace and HTML tags from the query text.
    """
    seen_ids = set()
    cleaned = []

    for ticket in tickets:
        ticket_id = ticket.get("ticket_id")

        if ticket_id in seen_ids:
            continue
        seen_ids.add(ticket_id)

        query = ticket.get("query")
        if not is_valid_query(query):
            continue

        cleaned_ticket = dict(ticket)          # copy so we don't change the original
        cleaned_ticket["query"] = clean_query(query)
        cleaned.append(cleaned_ticket)

    return cleaned


# ---------------------------------------------------------------------------
# 2. Basic NLP preprocessing
# ---------------------------------------------------------------------------
def simple_stem(word):
    """
    Bonus: a very small rule-based stemmer that strips common English suffixes.
    It is intentionally conservative so short words are left alone.
    """
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"            # policies -> policy
    if len(word) > 5 and word.endswith("ing"):
        return word[:-3]                  # flickering -> flicker
    if len(word) > 4 and word.endswith("ed"):
        return word[:-2]                  # updated -> updat (rough, but consistent)
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]                  # days -> day, receipts -> receipt
    return word


def preprocess_text(text, use_stemming=True):
    """
    Lowercase -> remove punctuation -> tokenize -> remove stop words -> (optional) stem.
    Returns a list of tokens.
    """
    text = text.lower()

    # Join hyphenated words first so "wi-fi" -> "wifi" and "full-time" -> "fulltime"
    text = re.sub(r"(?<=\w)-(?=\w)", "", text)

    # Replace every remaining non-alphanumeric character with a space
    text = NON_ALPHANUMERIC_PATTERN.sub(" ", text)

    tokens = text.split()
    tokens = [t for t in tokens if t not in STOP_WORDS]

    if use_stemming:
        tokens = [simple_stem(t) for t in tokens]

    return tokens


# ---------------------------------------------------------------------------
# 3. Summary statistics
# ---------------------------------------------------------------------------
def analyze_tickets(cleaned_tickets, output_path=OUTPUT_FILE, top_n=5):
    """
    - Count valid tickets per category.
    - Print the top N keywords across all queries.
    - Save cleaned + tokenized records to JSON.
    """
    category_counts = Counter(t["category"] for t in cleaned_tickets)

    records = []
    all_tokens = []
    for ticket in cleaned_tickets:
        tokens = preprocess_text(ticket["query"])
        all_tokens.extend(tokens)
        records.append({**ticket, "tokens": tokens})

    top_keywords = Counter(all_tokens).most_common(top_n)

    print("Valid tickets per category:")
    print(dict(category_counts))
    print(f"\nTop {top_n} keywords:")
    for word, count in top_keywords:
        print(f"  {word}: {count}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)
    print(f"\nSaved {len(records)} cleaned tickets to {output_path}")

    return dict(category_counts), top_keywords


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main():
    raw_tickets = load_tickets(INPUT_FILE)
    print(f"Loaded {len(raw_tickets)} raw tickets")

    cleaned = clean_tickets(raw_tickets)
    print(f"{len(cleaned)} tickets remain after cleaning\n")

    analyze_tickets(cleaned)


if __name__ == "__main__":
    main()

import csv
import os
import random
from typing import List, Dict, Tuple, Optional
import xml.etree.ElementTree as ET

BOOK_FILE_CANDIDATES = ["books.csv", "books-en.csv"]
BIBLIOGRAPHY_OUTPUT = "bibliography.txt"
CURRENCY_FILE = "currency.xml"
VARIANT_NUMBER = 5  # Used as result limitation for author search per assignment wording


def detect_book_file() -> Optional[str]:
    for fname in BOOK_FILE_CANDIDATES:
        if os.path.isfile(fname):
            return fname
    return None


def _normalize_books(rows: List[Dict[str, str]]) -> None:
    """Map dataset-specific column names to internal generic ones."""
    for r in rows:
        if 'Book-Title' in r and 'Title' not in r:
            r['Title'] = r.get('Book-Title', '')
        if 'Book-Author' in r and 'Author' not in r:
            r['Author'] = r.get('Book-Author', '')
        if 'Year-Of-Publication' in r and 'Year' not in r:
            r['Year'] = r.get('Year-Of-Publication', '')


def load_books(path: str) -> List[Dict[str, str]]:
    # Try several common encodings; fall back to a replacement strategy so the program keeps working.
    # Many public book datasets ship as Windows-1252 / Latin-1 or CP1251 (Cyrillic) instead of UTF-8.
    candidate_encodings = ["utf-8-sig", "utf-8", "cp1251", "cp1252", "latin-1"]
    last_err: Optional[UnicodeDecodeError] = None
    for enc in candidate_encodings:
        try:
            with open(path, 'r', encoding=enc, newline='') as f:
                sample = f.read(4096)
                f.seek(0)
                delimiter = ';' if sample.count(';') > sample.count(',') else ','
                reader = csv.DictReader(f, delimiter=delimiter)
                data = list(reader)
            if enc not in ("utf-8", "utf-8-sig"):
                print(f"[info] Loaded '{path}' using fallback encoding: {enc}")
            if delimiter == ';':
                print(f"[info] Detected semicolon delimiter.")
            _normalize_books(data)
            return data
        except UnicodeDecodeError as e:
            last_err = e
            continue
    # Final fallback: decode as UTF-8 replacing invalid bytes so execution can proceed.
    print(f"[warning] Could not decode file cleanly with tried encodings. Using utf-8 with replacement characters. Error: {last_err}")
    with open(path, 'r', encoding='utf-8', errors='replace', newline='') as f:
        sample = f.read(4096)
        f.seek(0)
        delimiter = ';' if sample.count(';') > sample.count(',') else ','
        reader = csv.DictReader(f, delimiter=delimiter)
        data = list(reader)
    _normalize_books(data)
    return data


def count_titles_longer_than(books: List[Dict[str, str]], length: int = 30) -> int:
    title_field = "Title"
    return sum(1 for b in books if b.get(title_field, "").strip() and len(b.get(title_field, "").strip()) > length)


def search_books_by_author(books: List[Dict[str, str]], author_query: str, limit: int = VARIANT_NUMBER) -> List[Dict[str, str]]:
    aq = author_query.lower()
    results = [b for b in books if aq in (b.get("Author", "") or "").lower()]
    return results[:limit]


def generate_bibliography(books: List[Dict[str, str]], n: int = 20, output: str = BIBLIOGRAPHY_OUTPUT) -> List[str]:
    if not books:
        return []
    sample = random.sample(books, k=min(n, len(books)))
    lines = []
    for idx, b in enumerate(sample, start=1):
        author = (b.get("Author") or "Unknown Author").strip()
        title = (b.get("Title") or "Untitled").strip()
        year = (b.get("Year") or b.get("PublicationYear") or "n.d.").strip()
        line = f"{idx:02d}. {author}. {title} - {year}"
        lines.append(line)
    with open(output, 'w', encoding='utf-8') as f:
        f.write("\n".join(lines))
    return lines


def list_unique_tags_or_publishers(book_file: str, books: List[Dict[str, str]]) -> List[str]:
    if book_file == "books-en.csv":
        # Unique publishers
        candidates = { (b.get("Publisher") or b.get("publisher") or "").strip() for b in books }
    else:
        # Unique tags (assume comma or semicolon separated in a field named Tags / Tag / tags)
        raw_tags = []
        for b in books:
            for field in ["Tags", "Tag", "tags"]:
                if field in b and b[field].strip():
                    raw_tags.extend([t.strip() for t in b[field].replace(";", ",").split(",") if t.strip()])
        candidates = set(raw_tags)
    return sorted([c for c in candidates if c])


def _find_numeric_field_for_popularity(books: List[Dict[str, str]]) -> Optional[str]:
    preferred_fields = ["Downloads", "Popularity", "Reviews", "Rating", "Count", "Price"]
    if not books:
        return None
    for field in preferred_fields:
        for b in books[:50]:  # sample
            val = b.get(field)
            if val is None or val == "":
                continue
            try:
                float(str(val).replace(',', '.'))
                return field
            except Exception:
                continue
    return None


def top_popular_books(books: List[Dict[str, str]], n: int = 20) -> List[Dict[str, str]]:
    field = _find_numeric_field_for_popularity(books)
    if not field:
        return books[:n]  # fallback
    def parse_val(v: str) -> float:
        try:
            return float((str(v) or "0").replace(',', '.'))
        except Exception:
            return 0.0
    sorted_books = sorted(books, key=lambda b: parse_val(b.get(field, "0")), reverse=True)
    return sorted_books[:n]


def parse_currency_xml(path: str = CURRENCY_FILE) -> Tuple[List[str], List[float]]:
    if not os.path.isfile(path):
        return [], []
    tree = ET.parse(path)
    root = tree.getroot()
    char_codes = []
    values = []
    # Common structure: <Valute> <CharCode>USD</CharCode> <Value>92,1234</Value> ...
    for valute in root.findall('.//'):  # iterate through all elements to be robust
        if valute.tag.lower().endswith('valute'):
            char_code_el = valute.find('.//CharCode')
            value_el = valute.find('.//Value')
            if char_code_el is not None and value_el is not None:
                code = char_code_el.text.strip() if char_code_el.text else ''
                raw_val = value_el.text.strip() if value_el.text else '0'
                try:
                    val = float(raw_val.replace(' ', '').replace(',', '.'))
                except ValueError:
                    continue
                char_codes.append(code)
                values.append(val)
    return char_codes, values


def main():
    book_file = detect_book_file()
    if not book_file:
        print("No book CSV file found. Place 'books.csv' or 'books-en.csv' in the working directory.")
        return
    books = load_books(book_file)

    # 1. Number of records where Title length > 30
    long_title_count = count_titles_longer_than(books, 30)
    print(f"Titles longer than 30 chars: {long_title_count}")

    # 2. Author search (example usage). Prompt user.
    try:
        author_query = input("Enter author search query (leave blank to skip): ").strip()
    except EOFError:
        author_query = ''
    if author_query:
        matches = search_books_by_author(books, author_query)
        print(f"Found {len(matches)} (limited to {VARIANT_NUMBER}) results:")
        for m in matches:
            print(f" - {m.get('Author','?')} : {m.get('Title','?')}")

    # 3. Generate bibliography of 20 arbitrary records
    bib_lines = generate_bibliography(books, 20, BIBLIOGRAPHY_OUTPUT)
    print(f"Bibliography generated in '{BIBLIOGRAPHY_OUTPUT}' with {len(bib_lines)} entries.")

    # Additional Task A: unique tags or publishers
    uniques = list_unique_tags_or_publishers(book_file, books)
    label = "publishers" if book_file == "books-en.csv" else "tags"
    print(f"Unique {label} ({len(uniques)}):")
    print(", ".join(uniques[:50]) + (" ..." if len(uniques) > 50 else ""))

    # Additional Task B: top 20 most popular books
    top20 = top_popular_books(books, 20)
    print("Top 20 popular books (heuristic):")
    for i, b in enumerate(top20, start=1):
        print(f"{i:02d}. {b.get('Title','?')} | {b.get('Author','?')}")

    # Currency XML parsing according to variant (two separate lists: CharCode and Value)
    char_codes, values = parse_currency_xml(CURRENCY_FILE)
    if char_codes:
        print(f"Currency CharCodes ({len(char_codes)}): {char_codes[:20]}{' ...' if len(char_codes)>20 else ''}")
        print(f"Currency Values ({len(values)}): {values[:20]}{' ...' if len(values)>20 else ''}")
    else:
        print("currency.xml not found or no data parsed.")


if __name__ == "__main__":
    main()
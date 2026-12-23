
from dataclasses import dataclass
from datetime import date
from pathlib import Path
import re


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_KNOWLEDGE_DIR = PROJECT_ROOT / "erp" / "knowledge"


PERSIAN_DIGITS = str.maketrans(
    "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
    "01234567890123456789",
)


@dataclass(frozen=True)
class KnowledgeDocument:
    document_id: str
    title: str
    content: str
    valid_from: date | None
    valid_to: date | None
    source_path: str


def normalize_digits(value: str) -> str:
    """Convert Persian and Arabic digits to English digits."""
    return value.translate(PERSIAN_DIGITS)


def parse_date(value: str) -> date:
    """Parse dates in YYYY/MM/DD or YYYY-MM-DD format."""
    normalized = normalize_digits(value.strip())
    normalized = normalized.replace("-", "/")

    parts = normalized.split("/")

    if len(parts) != 3:
        raise ValueError(f"Invalid date format: {value}")

    year, month, day = map(int, parts)

    # Knowledge document dates are Gregorian.
    return date(year, month, day)


def parse_heading(
    heading: str,
) -> tuple[str, str, date | None, date | None]:
    """
    Parse a heading such as:
    # CRM-01 | مشتری فعال | معتبر از ۲۰۲۵/۰۱/۰۱
    """

    pattern = (
        r"^#\s*"
        r"(?P<document_id>[A-Za-z0-9_-]+)\s*\|\s*"
        r"(?P<title>.*?)\s*\|\s*"
        r"(?P<validity>.+?)\s*$"
    )

    match = re.match(pattern, heading.strip())

    if not match:
        raise ValueError(
            f"Invalid knowledge document heading: {heading}"
        )

    document_id = match.group("document_id").strip()
    title = match.group("title").strip()
    validity = normalize_digits(match.group("validity"))

    date_pattern = (
        r"\d{4}\s*[/\-]\s*\d{1,2}\s*[/\-]\s*\d{1,2}"
    )

    date_strings = re.findall(date_pattern, validity)

    valid_from = None
    valid_to = None

    if len(date_strings) >= 2:
        valid_from = parse_date(date_strings[0])
        valid_to = parse_date(date_strings[1])

    elif len(date_strings) == 1:
        parsed = parse_date(date_strings[0])

        if "معتبر تا" in validity:
            valid_to = parsed
        else:
            valid_from = parsed

    if (
        valid_from is not None
        and valid_to is not None
        and valid_to < valid_from
    ):
        raise ValueError(
            f"Invalid validity range in {document_id}"
        )

    return document_id, title, valid_from, valid_to


def load_document(file_path: Path) -> KnowledgeDocument:
    """Load one Markdown knowledge document."""

    content = file_path.read_text(encoding="utf-8-sig").strip()

    if not content:
        raise ValueError(f"Empty knowledge document: {file_path}")

    lines = content.splitlines()
    heading = next(
        (line for line in lines if line.strip()),
        None,
    )

    if heading is None:
        raise ValueError(f"Missing heading: {file_path}")

    document_id, title, valid_from, valid_to = parse_heading(
        heading
    )

    return KnowledgeDocument(
        document_id=document_id,
        title=title,
        content=content,
        valid_from=valid_from,
        valid_to=valid_to,
        source_path=file_path.relative_to(
            PROJECT_ROOT
        ).as_posix(),
    )


def load_documents(
    knowledge_dir: Path = DEFAULT_KNOWLEDGE_DIR,
) -> list[KnowledgeDocument]:
    """
    Load all Markdown documents from the knowledge directory.

    Documents are returned in a deterministic order.
    """

    knowledge_dir = Path(knowledge_dir)

    if not knowledge_dir.exists():
        raise FileNotFoundError(
            f"Knowledge directory not found: {knowledge_dir}"
        )

    if not knowledge_dir.is_dir():
        raise NotADirectoryError(
            f"Not a directory: {knowledge_dir}"
        )

    files = sorted(knowledge_dir.glob("*.md"))

    if not files:
        raise FileNotFoundError(
            f"No Markdown documents found in: {knowledge_dir}"
        )

    documents = []
    seen_ids = set()

    for file_path in files:
        document = load_document(file_path)

        if document.document_id in seen_ids:
            raise ValueError(
                f"Duplicate document ID: {document.document_id}"
            )

        seen_ids.add(document.document_id)
        documents.append(document)

    return documents
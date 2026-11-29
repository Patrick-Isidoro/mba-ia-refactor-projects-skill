from datetime import datetime, timezone


def utcnow():
    """Data/hora UTC sem tzinfo, compatível com as colunas DateTime já gravadas no SQLite."""
    return datetime.now(timezone.utc).replace(tzinfo=None)

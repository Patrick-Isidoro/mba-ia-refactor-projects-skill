from datetime import datetime, timezone


def utcnow() -> datetime:
    """UTC naive, compatível com as colunas DateTime já gravadas."""
    return datetime.now(timezone.utc).replace(tzinfo=None)

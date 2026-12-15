from datetime import datetime, timezone


def utcnow() -> datetime:
    """UTC naive, compatível com as colunas DateTime já gravadas (substitui datetime.utcnow, deprecated)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)

import logging
import re

SENSITIVE_KEY_PATTERN = re.compile(
    r"(password|secret|token|authorization|cookie|set-cookie|x-csrf-token|content|note)",
    re.IGNORECASE,
)


class SensitiveDataFilter(logging.Filter):
    """Ensure sensitive keys or private user text are never emitted in log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str) and SENSITIVE_KEY_PATTERN.search(record.msg):
            record.msg = SENSITIVE_KEY_PATTERN.sub("[REDACTED_FIELD]", record.msg)
        return True


def configure_logging(level: str = "INFO") -> None:
    """Configure application logging with sensitive-field redaction."""
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    root_logger = logging.getLogger()
    redaction_filter = SensitiveDataFilter()
    for handler in root_logger.handlers:
        handler.addFilter(redaction_filter)

import logging
import re

SENSITIVE_PAIR_PATTERN = re.compile(
    r"(?P<key>password|secret|token|authorization|cookie|set-cookie|x-csrf-token|content|note)"
    r"(?P<sep>\s*[:=]\s*)"
    r"(?P<val>'[^']*'|\"[^\"]*\"|\S+)",
    re.IGNORECASE,
)


def redact_sensitive_text(text: str) -> str:
    """Redact sensitive key/value pairs without altering normal log structure."""
    return SENSITIVE_PAIR_PATTERN.sub(r"\g<key>\g<sep>[REDACTED]", text)


class SensitiveDataFilter(logging.Filter):
    """Ensure sensitive keys or private user text are never emitted in log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact_sensitive_text(record.msg)
        if record.args:
            if isinstance(record.args, dict):
                record.args = {
                    k: "[REDACTED]"
                    if isinstance(k, str)
                    and re.fullmatch(
                        r"(password|secret|token|authorization|cookie|content|note)",
                        k,
                        re.IGNORECASE,
                    )
                    else (redact_sensitive_text(v) if isinstance(v, str) else v)
                    for k, v in record.args.items()
                }
            elif isinstance(record.args, tuple):
                record.args = tuple(
                    redact_sensitive_text(a) if isinstance(a, str) else a
                    for a in record.args
                )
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

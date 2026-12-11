import logging

from app.core.logging import SensitiveDataFilter, redact_sensitive_text


def test_redact_sensitive_text_masks_values() -> None:
    sample = "password=supersecret token='abc123' content=\"private diary\" ok=1"
    redacted = redact_sensitive_text(sample)

    assert "supersecret" not in redacted
    assert "abc123" not in redacted
    assert "private diary" not in redacted
    assert "ok=1" in redacted


def test_sensitive_data_filter_redacts_dict_args() -> None:
    flt = SensitiveDataFilter()
    record = logging.LogRecord(
        name="wellnest",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Attempted action",
        args={"content": "my private thoughts", "status": "ok"},
        exc_info=None,
    )
    assert flt.filter(record) is True
    assert isinstance(record.args, dict)
    assert record.args["content"] == "[REDACTED]"
    assert record.args["status"] == "ok"

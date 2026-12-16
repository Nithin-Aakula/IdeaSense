import json
import logging
import re

SECRET_PATTERNS = [
    (re.compile(r'(Bearer\s+)[A-Za-z0-9\-\._~\+\/]+=*', re.IGNORECASE), r'\1[REDACTED_TOKEN]'),
    (re.compile(r'(nvapi-[A-Za-z0-9\-_]+)', re.IGNORECASE), '[REDACTED_NVIDIA_KEY]'),
    (re.compile(r'(AQ\.[A-Za-z0-9\-_]+)', re.IGNORECASE), '[REDACTED_GEMINI_KEY]'),
    (re.compile(r'(["\']?(?:password|secret|api_key|token|problem_statement|proposed_solution)["\']?\s*[:=]\s*["\']?)([^"\'\s,}]+)', re.IGNORECASE), r'\1[REDACTED]'),
    (re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'), '[REDACTED_EMAIL]'),
]


def scrub_sensitive_text(text: str) -> str:
    if not text:
        return ""
    scrubbed = str(text)
    for pattern, repl in SECRET_PATTERNS:
        scrubbed = pattern.sub(repl, scrubbed)
    return scrubbed


class SensitiveDataScrubbingFilter(logging.Filter):
    """Strips secrets, tokens, emails, and private idea fields from all log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = scrub_sensitive_text(record.msg)
        if record.args:
            if isinstance(record.args, tuple):
                record.args = tuple(
                    scrub_sensitive_text(str(a)) if isinstance(a, str) else a
                    for a in record.args
                )
            elif isinstance(record.args, dict):
                record.args = {
                    k: (scrub_sensitive_text(str(v)) if isinstance(v, str) else v)
                    for k, v in record.args.items()
                }
        return True


class JsonScrubbedFormatter(logging.Formatter):
    """Structured JSON formatter guaranteeing clean, scrubbed telemetry logs."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            'timestamp': self.formatTime(record, self.datefmt),
            'level': record.levelname,
            'logger': record.name,
            'message': scrub_sensitive_text(record.getMessage()),
        }
        if record.exc_info:
            payload['exception'] = scrub_sensitive_text(self.formatException(record.exc_info))
        return json.dumps(payload)

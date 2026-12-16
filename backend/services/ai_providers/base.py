import re
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class CompanyEnrichment(BaseModel):
    company_name: str
    verified: bool = True
    summary: str
    domain: str
    key_capabilities: List[str] = Field(default_factory=list)

def sanitize_untrusted_text(text: str, max_chars: int = 4000) -> str:
    """
    Sanitize scraped web content to defend against prompt injection attacks.
    Strips system control markers, overrides, and excessive tokens.
    """
    if not text:
        return ""

    # Strip dangerous instruction-overriding phrases
    adversarial_patterns = [
        r'(?i)ignore\s+(all\s+)?(previous|prior)\s+instructions',
        r'(?i)you\s+are\s+now\s+in\s+developer\s+mode',
        r'(?i)system\s*:\s*',
        r'(?i)<\s*system\s*>',
        r'(?i)<\s*/\s*system\s*>',
        r'(?i)reveal\s+(the\s+)?secret',
    ]
    sanitized = text
    for pattern in adversarial_patterns:
        sanitized = re.sub(pattern, '[REDACTED_OVERRIDE_ATTEMPT]', sanitized)

    # Normalize whitespace and truncate
    sanitized = re.sub(r'\s+', ' ', sanitized).strip()
    return sanitized[:max_chars]

class BaseAIProvider(ABC):
    """Abstract vendor-agnostic AI provider interface."""

    @abstractmethod
    def generate_embedding(self, text: str) -> List[float]:
        """Generate a dense vector embedding for semantic search."""
        pass

    @abstractmethod
    def generate_anonymized_summary(self, problem_statement: str, domain: str) -> str:
        """Synthesize an anonymized, high-level summary protecting implementation specifics."""
        pass

    @abstractmethod
    def enrich_company_profile(
        self,
        name: str,
        state: str,
        industry: str,
        sector: str,
        scraped_text: str = ""
    ) -> CompanyEnrichment:
        """Ground and summarize a company profile using structured extraction."""
        pass

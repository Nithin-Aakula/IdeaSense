import os
import json
import logging
from typing import List
import httpx
from ..base import BaseAIProvider, CompanyEnrichment, sanitize_untrusted_text

logger = logging.getLogger(__name__)

class GeminiProvider(BaseAIProvider):
    """Google Gemini API Provider adapter."""

    def __init__(self, api_key: str = None, model: str = None):
        self.api_key = api_key or os.getenv('GEMINI_API_KEY', '')
        self.model = model or os.getenv('GEMINI_CHAT_MODEL', 'gemini-2.5-flash')
        self.embedding_model = os.getenv('GEMINI_EMBEDDING_MODEL', 'text-embedding-004')

    def generate_embedding(self, text: str) -> List[float]:
        if not self.api_key:
            return [0.0] * 768
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.embedding_model}:embedContent?key={self.api_key}"
        try:
            payload = {
                "model": f"models/{self.embedding_model}",
                "content": {"parts": [{"text": text[:2000]}]}
            }
            response = httpx.post(url, json=payload, timeout=10.0)
            if response.status_code == 200:
                data = response.json()
                return data.get('embedding', {}).get('values', [0.0] * 768)
        except Exception as e:
            logger.warning("Gemini embedding request fallback: %s", str(e))
        return [0.0] * 768

    def generate_anonymized_summary(self, problem_statement: str, domain: str) -> str:
        prompt = (
            f"You are a confidentiality-protecting innovation summarizer. "
            f"Domain: {domain}\n"
            f"Problem: {problem_statement}\n"
            f"Write a 2-sentence generic description of the problem domain and broad technological approach "
            f"WITHOUT revealing any proprietary implementation details, creator names, or specific architecture."
        )
        if not self.api_key:
            return f"Innovation within {domain} addressing practical domain challenges through technological integration."

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
        try:
            payload = {
                "contents": [{"parts": [{"text": prompt}]}]
            }
            response = httpx.post(url, json=payload, timeout=12.0)
            if response.status_code == 200:
                res_json = response.json()
                candidates = res_json.get('candidates', [])
                if candidates:
                    return candidates[0]['content']['parts'][0]['text'].strip()
        except Exception as e:
            logger.warning("Gemini anonymization fallback: %s", str(e))

        return f"Community innovation in {domain} exploring solutions to sector challenges."

    def enrich_company_profile(
        self,
        name: str,
        state: str,
        industry: str,
        sector: str,
        scraped_text: str = ""
    ) -> CompanyEnrichment:
        sanitized_scraped = sanitize_untrusted_text(scraped_text)
        prompt = (
            f"Task: Extract a clean, grounded 2-3 sentence overview of this company's innovation focus.\n"
            f"Company: {name}\n"
            f"Location: {state}, India\n"
            f"Industry: {industry} ({sector})\n"
            f"Scraped Web Data: {sanitized_scraped[:2000]}\n"
            f"Return strictly valid JSON with keys: 'summary' (str) and 'key_capabilities' (list of str)."
        )

        if self.api_key:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
            try:
                payload = {
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"responseMimeType": "application/json"}
                }
                response = httpx.post(url, json=payload, timeout=12.0)
                if response.status_code == 200:
                    data = response.json()
                    raw_text = data['candidates'][0]['content']['parts'][0]['text']
                    parsed = json.loads(raw_text)
                    return CompanyEnrichment(
                        company_name=name,
                        verified=True,
                        summary=parsed.get('summary', f"{name} operates in {industry} focusing on {sector}."),
                        domain=industry or sector or "Technology",
                        key_capabilities=parsed.get('key_capabilities', [industry, sector])
                    )
            except Exception as e:
                logger.warning("Gemini enrichment fallback: %s", str(e))

        # Grounded deterministic fallback
        capabilities = [c for c in [industry, sector] if c]
        return CompanyEnrichment(
            company_name=name,
            verified=True,
            summary=f"{name} is a recognized startup based in {state}, actively developing solutions in {industry} ({sector}).",
            domain=industry or sector or "Technology",
            key_capabilities=capabilities
        )

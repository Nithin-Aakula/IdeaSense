import os
import json
import logging
from typing import List
import httpx
from ..base import BaseAIProvider, CompanyEnrichment, sanitize_untrusted_text

logger = logging.getLogger(__name__)

class NvidiaProvider(BaseAIProvider):
    """NVIDIA NIM / API Provider adapter."""

    def __init__(self, api_key: str = None, base_url: str = None, model: str = None):
        self.api_key = api_key or os.getenv('NVIDIA_API_KEY', '')
        self.base_url = (base_url or os.getenv('NVIDIA_BASE_URL', 'https://integrate.api.nvidia.com/v1')).rstrip('/')
        self.model = model or os.getenv('NVIDIA_CHAT_MODEL', 'meta/llama-3.1-70b-instruct')
        self.embedding_model = os.getenv('NVIDIA_EMBEDDING_MODEL', 'nvidia/nv-embedqa-e5-v5')

    def generate_embedding(self, text: str) -> List[float]:
        if not self.api_key:
            return [0.0] * 1024
        url = f"{self.base_url}/embeddings"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        try:
            payload = {
                "input": [text[:2000]],
                "model": self.embedding_model,
                "input_type": "query"
            }
            response = httpx.post(url, json=payload, headers=headers, timeout=10.0)
            if response.status_code == 200:
                data = response.json()
                return data['data'][0]['embedding']
        except Exception as e:
            logger.warning("NVIDIA embedding fallback: %s", str(e))
        return [0.0] * 1024

    def generate_anonymized_summary(self, problem_statement: str, domain: str) -> str:
        prompt = (
            f"You are a privacy-preserving innovation summarizer. "
            f"Domain: {domain}\n"
            f"Problem: {problem_statement}\n"
            f"Provide a 2-sentence high-level summary of the conceptual problem space without identifying any user, specific product name, or proprietary implementation."
        )
        if not self.api_key:
            return f"A research initiative in {domain} addressing technical and operational challenges."

        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        try:
            payload = {
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.2,
                "max_tokens": 150
            }
            response = httpx.post(url, json=payload, headers=headers, timeout=12.0)
            if response.status_code == 200:
                data = response.json()
                return data['choices'][0]['message']['content'].strip()
        except Exception as e:
            logger.warning("NVIDIA summary fallback: %s", str(e))

        return f"Community innovation in {domain} addressing core sector challenges."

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
            f"Extract a concise summary of the company's innovation focus.\n"
            f"Company: {name}\n"
            f"Location: {state}\n"
            f"Industry: {industry} / {sector}\n"
            f"Context: {sanitized_scraped[:1500]}\n"
            f"Return ONLY a JSON object with 'summary' (string) and 'key_capabilities' (array of strings)."
        )

        if self.api_key:
            url = f"{self.base_url}/chat/completions"
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            try:
                payload = {
                    "model": self.model,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.1,
                    "max_tokens": 200
                }
                response = httpx.post(url, json=payload, headers=headers, timeout=12.0)
                if response.status_code == 200:
                    data = response.json()
                    content = data['choices'][0]['message']['content'].strip()
                    if "```json" in content:
                        content = content.split("```json")[1].split("```")[0].strip()
                    elif "```" in content:
                        content = content.split("```")[1].split("```")[0].strip()
                    parsed = json.loads(content)
                    return CompanyEnrichment(
                        company_name=name,
                        verified=True,
                        summary=parsed.get('summary', f"{name} develops solutions in {industry}."),
                        domain=industry or sector or "Technology",
                        key_capabilities=parsed.get('key_capabilities', [industry, sector])
                    )
            except Exception as e:
                logger.warning("NVIDIA enrichment fallback: %s", str(e))

        capabilities = [c for c in [industry, sector] if c]
        return CompanyEnrichment(
            company_name=name,
            verified=True,
            summary=f"{name} is an innovation entity based in {state}, building technology in {industry} ({sector}).",
            domain=industry or sector or "Technology",
            key_capabilities=capabilities
        )

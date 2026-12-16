import urllib.robotparser
import urllib.parse
import logging
import httpx
from bs4 import BeautifulSoup
from backend.services.ai_providers.base import sanitize_untrusted_text

logger = logging.getLogger(__name__)

class PoliteCrawler:
    """
    Polite web crawler enforcing:
    1. Strict robots.txt compliance
    2. Request timeouts (default 5.0s)
    3. Maximum response size guard (1 MB) to prevent denial of service
    4. Content-type check (text/html only)
    5. Clean HTML text extraction with prompt-injection defense
    """

    def __init__(self, user_agent: str = "IdeaSense-InnovationBot/1.0 (+https://ideasense.network/bot)"):
        self.user_agent = user_agent
        self.robot_parsers = {}

    def is_allowed(self, url: str) -> bool:
        try:
            parsed = urllib.parse.urlparse(url)
            base_url = f"{parsed.scheme}://{parsed.netloc}"
            if base_url not in self.robot_parsers:
                rp = urllib.robotparser.RobotFileParser()
                rp.set_url(f"{base_url}/robots.txt")
                try:
                    with httpx.Client(timeout=3.0) as client:
                        resp = client.get(f"{base_url}/robots.txt", headers={"User-Agent": self.user_agent})
                        if resp.status_code == 200:
                            rp.parse(resp.text.splitlines())
                        else:
                            rp.allow_all = True
                except Exception:
                    rp.allow_all = True
                self.robot_parsers[base_url] = rp
            return self.robot_parsers[base_url].can_fetch(self.user_agent, url)
        except Exception:
            return False

    def fetch_page_text(self, url: str) -> str:
        if not self.is_allowed(url):
            logger.info("Blocked by robots.txt: %s", url)
            return ""

        headers = {"User-Agent": self.user_agent}
        try:
            with httpx.Client(timeout=5.0, follow_redirects=True) as client:
                resp = client.get(url, headers=headers)
                content_type = resp.headers.get("content-type", "").lower()
                if "text/html" not in content_type:
                    return ""
                # Enforce 1MB limit
                if len(resp.content) > 1024 * 1024:
                    return ""
                soup = BeautifulSoup(resp.text, "html.parser")
                for tag in soup(["script", "style", "nav", "footer", "header"]):
                    tag.extract()
                raw_text = soup.get_text(separator=" ", strip=True)
                return sanitize_untrusted_text(raw_text, max_chars=4000)
        except Exception as e:
            logger.warning("Crawler fetch failed for %s: %s", url, str(e))
            return ""

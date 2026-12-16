import os
import uuid
import logging
import httpx
from typing import Optional

logger = logging.getLogger(__name__)

ALLOWED_ATTACHMENT_EXTENSIONS = {'.pdf', '.png', '.jpg', '.jpeg', '.svg', '.md', '.txt'}
MAX_ATTACHMENT_BYTES = 5 * 1024 * 1024  # 5 MB


class PrivateAttachmentStorage:
    """
    Manages private attachments in Supabase Storage (private bucket)
    with time-limited signed URLs. Never exposes permanent public links.
    """

    def __init__(self):
        self.supabase_url = os.getenv('SUPABASE_URL', '').rstrip('/')
        self.service_key = os.getenv('SUPABASE_SERVICE_ROLE_KEY', '')
        self.bucket = os.getenv('SUPABASE_ATTACHMENT_BUCKET', 'idea-attachments')

    def validate_filename(self, filename: str, size_bytes: int) -> None:
        _, ext = os.path.splitext(filename.lower())
        if ext not in ALLOWED_ATTACHMENT_EXTENSIONS:
            raise ValueError(f"Unsupported attachment type: {ext}")
        if size_bytes > MAX_ATTACHMENT_BYTES:
            raise ValueError("Attachment exceeds maximum size of 5 MB.")

    def create_signed_download_url(self, object_path: str, expires_in_seconds: int = 300) -> Optional[str]:
        if not self.supabase_url or not self.service_key:
            return None
        endpoint = f"{self.supabase_url}/storage/v1/object/sign/{self.bucket}/{object_path.lstrip('/')}"
        headers = {
            "Authorization": f"Bearer {self.service_key}",
            "Content-Type": "application/json",
        }
        try:
            resp = httpx.post(
                endpoint,
                json={"expiresIn": expires_in_seconds},
                headers=headers,
                timeout=8.0,
            )
            if resp.status_code == 200:
                signed_path = resp.json().get("signedURL", "")
                if signed_path:
                    return f"{self.supabase_url}/storage/v1{signed_path}"
        except Exception as e:
            logger.warning("Failed to sign attachment URL: %s", str(e))
        return None

    @staticmethod
    def build_isolated_object_path(owner_id: int, idea_id: str, filename: str) -> str:
        safe_name = os.path.basename(filename).replace(" ", "_")
        return f"users/{owner_id}/ideas/{idea_id}/{uuid.uuid4().hex}_{safe_name}"

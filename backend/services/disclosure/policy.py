import re
from typing import Dict, Any, Optional
from apps.ideas.models import Idea
from apps.profiles.models import Profile

EMAIL_RE = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')
URL_RE = re.compile(r'https?://\S+|www\.\S+')
PHONE_RE = re.compile(r'\+?\d[\d\s\-\(\)]{7,}\d')
HANDLE_RE = re.compile(r'@[a-zA-Z0-9_]{2,}')


def redact_identifying_tokens(text: str, idea: Optional[Idea] = None) -> str:
    """
    Deterministically strips emails, URLs, phone numbers, social handles,
    and the idea's exact title or owner username from any text.
    """
    if not text:
        return ""

    cleaned = EMAIL_RE.sub('[REDACTED_CONTACT]', text)
    cleaned = URL_RE.sub('[REDACTED_LINK]', cleaned)
    cleaned = PHONE_RE.sub('[REDACTED_PHONE]', cleaned)
    cleaned = HANDLE_RE.sub('[REDACTED_HANDLE]', cleaned)

    if idea is not None:
        if idea.title and len(idea.title.strip()) >= 3:
            cleaned = re.sub(
                re.escape(idea.title.strip()),
                '[PROTECTED_CONCEPT]',
                cleaned,
                flags=re.IGNORECASE,
            )
        owner = getattr(idea, 'owner', None)
        if owner is not None:
            for token in (owner.username, owner.first_name, owner.last_name):
                if token and len(token.strip()) >= 3:
                    cleaned = re.sub(
                        r'\b' + re.escape(token.strip()) + r'\b',
                        '[INNOVATOR]',
                        cleaned,
                        flags=re.IGNORECASE,
                    )

    return cleaned.strip()


def build_policy_approved_summary(idea: Idea, explanation: str = "") -> str:
    """
    Produces a policy-compliant anonymized summary for Stage 1 (Potential Match).
    Never reveals owner identity, exact title, timestamps, or raw solution text.
    """
    safe_explanation = redact_identifying_tokens(explanation, idea=idea)
    stage_label = idea.get_development_stage_display()
    domain_label = redact_identifying_tokens(idea.domain or "General Innovation", idea=idea)
    base = (
        f"A member of the Idea Sense community is exploring a related concept in "
        f"{domain_label} ({stage_label})."
    )
    if safe_explanation:
        return f"{base} {safe_explanation}"
    return base


def build_consented_disclosure_payload(
    user,
    idea: Optional[Idea],
    consent_record,
) -> Dict[str, Any]:
    """
    Deterministic Stage 3 disclosure: returns ONLY the specific profile and idea
    fields that `user` explicitly agreed to share in `consent_record`.
    """
    if consent_record is None or consent_record.decision != 'GRANTED':
        return {'shared': False, 'fields': {}}

    fields: Dict[str, Any] = {}
    profile: Optional[Profile] = getattr(user, 'profile', None)

    if consent_record.share_display_name:
        display_name = (profile.display_name if profile and profile.display_name else user.username)
        fields['display_name'] = display_name

    if consent_record.share_email:
        fields['email'] = user.email

    if consent_record.share_broad_location and profile and profile.broad_location:
        fields['broad_location'] = profile.broad_location

    if idea is not None:
        if consent_record.share_idea_title:
            fields['idea_title'] = idea.title
        if consent_record.share_problem_statement:
            fields['problem_statement'] = idea.problem_statement
        if consent_record.share_proposed_solution:
            fields['proposed_solution'] = idea.proposed_solution

    return {'shared': True, 'fields': fields}

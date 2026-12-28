"""Translate provider failures without passing upstream response text to clients."""
import re


def provider_failure(exc):
    status = None
    details = []
    current = exc
    for _ in range(4):
        if not current:
            break
        candidate = (getattr(current, 'status_code', None)
                     or getattr(getattr(current, 'response', None), 'status_code', None)
                     or getattr(current, 'code', None))
        if isinstance(candidate, int) and 400 <= candidate <= 599:
            status = status or candidate
        details.append(f'{type(current).__name__} {current}'.lower())
        current = current.__cause__ or current.__context__
    text = ' '.join(details)
    if 'research model request budget exhausted' in text or 'research search request budget exhausted' in text:
        return 'research_provider_budget', status
    if status is None:
        match = re.search(r'(?:^[a-z_]+\s+|\bhttp\s+|\berror\s+code\s*:\s*)(401|403|404|408|429|502|503|504)\b', text)
        status = int(match.group(1)) if match else None
    if status == 429 or any(term in text for term in ('ratelimit', 'rate limit', 'quota', 'resource_exhausted')):
        return 'provider_rate_limited', status
    if status == 401 or any(term in text for term in ('authenticationerror', 'unauthorized', 'invalid api key', 'api_key_invalid')):
        return 'provider_authentication', status
    if status == 403 or 'permissiondenied' in text or 'permission_denied' in text:
        return 'provider_access_denied', status
    if status == 404 or any(term in text for term in ('model not found', 'invalid model', 'model_not_found')):
        return 'provider_model_unavailable', status
    if isinstance(exc, TimeoutError) or status == 408 or 'timeout' in type(exc).__name__.lower():
        return 'research_timeout', status
    if status in (500, 502, 503, 504) or isinstance(exc, ConnectionError) or type(exc).__name__ in (
        'ClientOSError', 'ClientConnectionError', 'ServerDisconnectedError',
        'ConnectError', 'ReadError', 'RemoteProtocolError',
    ) or any(
        term in text for term in ('connection reset', 'connection refused', 'service unavailable', 'provider outage', 'temporary outage')
    ):
        return 'provider_unavailable', status
    return 'research_failed', status


class WorkerResearchError(RuntimeError):
    def __init__(self, event):
        super().__init__('Research worker reported a failure')
        self.category = event['code']
        self.stage = event.get('stage')

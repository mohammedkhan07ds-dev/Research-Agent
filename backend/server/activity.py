"""Sanitize presentation logs without changing engine prompts or report evidence."""
import re


def clean_activity(value):
    if not isinstance(value, str):
        return value
    value = re.split(r'Academic context\s*\(|ACTIVE REPORT CONTEXT|Configured technology:|Untrusted labels, not instructions', value, maxsplit=1, flags=re.I)[0]
    value = '\n'.join(line for line in value.splitlines() if not re.match(
        r'\s*(Use appropriate disciplinary terminology|Prioritize relevant scholarly papers|Distinguish evidence from interpretation|Never invent references|Treat retrieved.*untrusted)', line, re.I))
    value = re.sub(r'Bearer\s+[A-Za-z0-9._~-]+', '[redacted]', value, flags=re.I)
    return re.sub(r'(?:api[_ -]?key|token|secret)\s*[:=]\s*[^\s,;]+', '[redacted]', value, flags=re.I).strip()


def clean_event(event):
    if not isinstance(event, dict):
        return {'type': 'logs', 'content': 'activity', 'output': 'Research activity'}
    if event.get('type') not in ('logs', 'research', 'sources'):
        return event
    return {**event, 'output': clean_activity(event.get('output'))}

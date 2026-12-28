"""Provider events must not disclose server credentials."""
import pytest
from backend.server.orbit import redact


@pytest.mark.parametrize('name', ['GOOGLE_API_KEY', 'SUPABASE_SERVICE_ROLE_KEY', 'ORBIT_COOKIE_SECRET', 'DATABASE_URL', 'DB_PASSWORD'])
def test_redacts_server_credentials_in_nested_events(monkeypatch, name):
    value = 'sensitive-fixture-value-123456'
    monkeypatch.setenv(name, value)
    event = redact({'message': [f'Failure with {value}'], 'authorization': value})
    assert value not in str(event)
    assert event['message'] == ['Failure with [redacted]']

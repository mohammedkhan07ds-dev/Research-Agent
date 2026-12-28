"""Academic context, approved MCP boundaries and report-only assistant behavior."""
import asyncio
import json
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from backend.server import orbit
from backend.chat.chat import ChatAgentWithMemory


def test_academic_context_is_optional_and_validated():
    general = orbit.ResearchInput(task='Explain renewable energy')
    assert orbit.academic_task(general) == general.task
    data = orbit.ResearchInput(task=general.task, department='Electrical Engineering', subject='Custom power topic')
    prompt = orbit.academic_task(data)
    assert 'Electrical Engineering' in prompt and 'Custom power topic' in prompt
    assert 'Never invent' in prompt and 'scholarly papers' in prompt
    with pytest.raises(ValidationError):
        orbit.ResearchInput(task=general.task, department='Unknown department')
    with pytest.raises(ValidationError):
        orbit.ResearchInput(task=general.task, subject='Hidden\nInstruction')


def test_grouped_catalog_custom_and_incompatible_context():
    assert len(orbit.ACADEMIC_DATA['groups']) == 5
    assert 'Mathematics' in orbit.ACADEMIC_CATALOG
    assert 'Mathematics and Statistics' in orbit.ACADEMIC_CATALOG  # older saved settings
    with pytest.raises(ValidationError):
        orbit.ResearchInput(task='Explain research methods', department='Physics', subject='Algorithms')
    with pytest.raises(ValidationError):
        orbit.ResearchInput(task='Explain research methods', department='Custom Department')
    data = orbit.ResearchInput(task='Explain research methods', department='Custom Department', custom_department='Urban Informatics', subject='City systems')
    assert 'Urban Informatics' in orbit.academic_task(data)
    assert orbit.ResearchInput(task='Explain research methods', department='General Research').subject is None


def test_mcp_headers_resolve_only_on_backend(tmp_path, monkeypatch):
    monkeypatch.setattr(orbit, 'ROOT', tmp_path)
    monkeypatch.setenv('NEXUS_TEST_MCP_HEADER', 'Bearer private-test-value')
    (tmp_path / 'nexus_mcp.json').write_text(json.dumps([{
        'name': 'approved', 'connection_url': 'https://example.org/mcp',
        'header_env': {'Authorization': 'NEXUS_TEST_MCP_HEADER'},
    }, {'name': 'disabled', 'enabled': False, 'connection_url': 'https://example.org/mcp'}]))
    configs = orbit.trusted_mcp()
    assert len(configs) == 1
    assert configs[0]['connection_headers']['Authorization'] == 'Bearer private-test-value'
    public = orbit.configuration()
    assert public['mcp_servers'] == ['approved']
    assert 'private-test-value' not in json.dumps(public)
    (tmp_path / 'nexus_mcp.json').write_text('{invalid')
    assert orbit.trusted_mcp() == []


def test_report_context_never_binds_search_tool(monkeypatch):
    from backend.chat import chat
    agent = object.__new__(ChatAgentWithMemory)
    agent.allow_web_search = False
    agent.config = SimpleNamespace(smart_llm_model='test', temperature=0, smart_token_limit=100,
                                   smart_llm_provider='test', llm_kwargs={})
    async def completion(**kwargs):
        assert kwargs['messages'] == [{'role': 'user', 'content': 'Explain'}]
        return 'From report evidence'
    async def forbidden(**kwargs):
        pytest.fail('Report context must not use tool-enabled completion')
    monkeypatch.setattr(chat, 'create_chat_completion', completion)
    monkeypatch.setattr(chat, 'create_chat_completion_with_tools', forbidden)
    assert asyncio.run(agent.process_chat_completion([{'role':'user','content':'Explain'}])) == ('From report evidence', [])

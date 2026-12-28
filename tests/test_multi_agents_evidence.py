"""Actual source metadata survives text-only workflows and synthesis failure."""
from unittest.mock import AsyncMock
import pytest
from multi_agents.agents import researcher as module
from multi_agents.workflow_errors import WorkflowStageError


async def test_evidence_reaches_workspace_before_failed_synthesis(monkeypatch):
    class Researcher:
        def __init__(self, **kwargs): pass
        async def conduct_research(self): pass
        def get_research_sources(self):
            return [{'url':'https://example.org/evidence', 'raw_content':'evidence '*500}]
        def get_source_urls(self): return ['https://example.org/evidence']
        async def write_report(self, **kwargs): raise TimeoutError()
    monkeypatch.setattr(module, 'GPTResearcher', Researcher)
    bridge = type('Bridge', (), {'send_json':AsyncMock()})()
    with pytest.raises(WorkflowStageError):
        await module.ResearchAgent(websocket=bridge).research('Question')
    event = bridge.send_json.call_args.args[0]
    assert event['type'] == 'sources'
    assert event['metadata'][0]['url'] == 'https://example.org/evidence'
    assert len(event['metadata'][0]['raw_content']) == 1500

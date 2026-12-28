from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

import gpt_researcher.actions.report_generation as report_generation
from gpt_researcher.utils.enum import Tone


def _cfg():
    return SimpleNamespace(
        smart_llm_model="test-model",
        smart_llm_provider="test-provider",
        llm_kwargs={},
        report_format="markdown",
        total_words=100,
        language="en",
        stream_output=False,
        smart_token_limit=4000,
    )


async def _generate(monkeypatch, side_effect):
    completion = AsyncMock(side_effect=side_effect)
    logger = MagicMock()
    monkeypatch.setattr(report_generation, "create_chat_completion", completion)
    monkeypatch.setattr(report_generation, "logger", logger)
    report = await report_generation.generate_report(
        query="What is solar power?",
        context="Solar panels turn sunlight into electricity.",
        agent_role_prompt="You are a research assistant.",
        report_type="research_report",
        tone=Tone.Objective,
        report_source="web",
        websocket=None,
        cfg=_cfg(),
    )
    return report, completion, logger


@pytest.mark.asyncio
@pytest.mark.parametrize("message", ["LLM connection refused", "401 invalid API key", "403 access denied"])
async def test_generate_report_does_not_retry_provider_failure_as_role_error(monkeypatch, message):
    with pytest.raises(RuntimeError, match=message):
        await _generate(monkeypatch, RuntimeError(message))

    assert report_generation.create_chat_completion.call_count == 1
    report_generation.logger.error.assert_called_with(
        "Report generation failed provider=%s model=%s exception=%s",
        "test-provider", "test-model", "RuntimeError",
    )


@pytest.mark.asyncio
async def test_generate_report_succeeds_on_fallback(monkeypatch):
    # First attempt fails (e.g. system role rejection), second attempt succeeds
    report, completion, logger = await _generate(
        monkeypatch, [ValueError("System role not supported"), "Report from fallback"]
    )

    assert report == "Report from fallback"
    assert completion.call_count == 2
    logger.error.assert_not_called()


@pytest.mark.asyncio
async def test_generate_report_succeeds_on_first_attempt(monkeypatch):
    report, completion, logger = await _generate(monkeypatch, ["Report from first attempt"])

    assert report == "Report from first attempt"
    assert completion.call_count == 1
    logger.error.assert_not_called()


@pytest.mark.asyncio
async def test_deep_report_saves_evidence_then_writes_without_streaming():
    from backend.report_type import BasicReport
    from multi_agents.workflow_errors import WorkflowStageError

    deep = BasicReport.__new__(BasicReport)
    deep.report_type = 'deep'
    deep.websocket = SimpleNamespace(send_json=AsyncMock())
    deep.gpt_researcher = SimpleNamespace(
        conduct_research=AsyncMock(),
        context='Collected evidence from published sources.',
        write_report=AsyncMock(side_effect=TimeoutError()),
    )
    with pytest.raises(WorkflowStageError) as failure:
        await deep.run()
    assert failure.value.stage == 'synthesis'
    deep.gpt_researcher.write_report.assert_awaited_once_with(stream_report=False)
    checkpoint = deep.websocket.send_json.await_args.args[0]
    assert checkpoint['type'] == 'research_checkpoint'
    assert 'Collected evidence from published sources.' in checkpoint['output']

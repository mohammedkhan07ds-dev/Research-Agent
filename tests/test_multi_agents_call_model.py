import pytest

@pytest.mark.asyncio
async def test_synthesis_stage_checkpoints_drafts_and_preserves_failure():
    from types import SimpleNamespace
    from multi_agents.agents.orchestrator import ChiefEditorAgent
    from multi_agents.workflow_errors import WorkflowStageError

    class Socket:
        events = []

        async def send_json(self, event):
            self.events.append(event)

    async def writer(_state):
        raise TimeoutError('fixture')

    chief = SimpleNamespace(websocket=Socket())
    run = ChiefEditorAgent._stage(chief, 'synthesis', writer)
    with pytest.raises(WorkflowStageError) as error:
        await run({'research_data':[{'Findings':'Sourced findings from a completed section.'}]})
    assert error.value.stage == 'synthesis'
    assert isinstance(error.value.__cause__, TimeoutError)
    assert chief.websocket.events[-1]['type'] == 'research_checkpoint'
    assert 'Sourced findings' in chief.websocket.events[-1]['output']


@pytest.mark.asyncio
async def test_writer_repairs_bad_shape_and_keeps_only_evidence_references(monkeypatch):
    from multi_agents.agents.writer import WriterAgent

    writer = WriterAgent()
    replies = iter([{'introduction':'Missing conclusion'}, {
        'introduction':'Introduction',
        'conclusion':'Conclusion',
        'sources':['[Evidence](https://example.org/evidence)', '[Invented](https://example.org/invented)'],
    }])

    async def next_reply(_state):
        return next(replies)

    monkeypatch.setattr(writer, 'write_sections', next_reply)
    result = await writer.run({
        'task': {},
        'research_data':[{'Findings':'See [Evidence](https://example.org/evidence).'}],
    })
    assert result['conclusion'] == 'Conclusion'
    assert result['sources'] == ['[Evidence](https://example.org/evidence)']

@pytest.mark.asyncio
async def test_multi_agent_planner_rejects_missing_outline(monkeypatch):
    from multi_agents.agents import editor

    async def no_outline(**kwargs):
        return None

    monkeypatch.setattr(editor, 'call_model', no_outline)
    with pytest.raises(ValueError, match='planning received an invalid outline'):
        await editor.EditorAgent().plan_research({'task': {'max_sections': 3}})


@pytest.mark.asyncio
async def test_multi_agent_model_does_not_discard_provider_failure(monkeypatch):
    from multi_agents.agents.utils import llms

    async def unavailable(**kwargs):
        raise ConnectionError('provider unavailable')

    monkeypatch.setattr(llms, 'create_chat_completion', unavailable)
    with pytest.raises(ConnectionError, match='provider unavailable'):
        await llms.call_model([{'role':'user','content':'outline'}], 'fixture', 'json')


@pytest.mark.asyncio
async def test_multi_agent_fallback_uses_configured_provider_after_transient_failure(monkeypatch):
    from multi_agents.agents.utils import llms

    monkeypatch.setenv('GROQ_API_KEY', 'fixture')
    monkeypatch.setenv('ORBIT_MULTI_AGENT_FALLBACK_LLM', 'groq:fixture-fallback')
    seen = []

    async def complete(**kwargs):
        seen.append((kwargs['llm_provider'], kwargs['model']))
        if len(seen) == 1:
            raise TimeoutError()
        return '{"title":"Recovered outline"}'

    monkeypatch.setattr(llms, 'create_chat_completion', complete)
    assert await llms.call_model([{'role':'user','content':'outline'}], 'fixture', 'json') == {
        'title':'Recovered outline'
    }
    assert seen[-1] == ('groq', 'fixture-fallback')
    assert len(seen) == 2


@pytest.mark.asyncio
async def test_call_model_gives_reasoning_models_the_smart_token_budget(monkeypatch):
    from gpt_researcher.config.config import Config
    from multi_agents.agents.utils import llms

    seen = {}

    async def fake_completion(**kwargs):
        seen.update(kwargs)
        return '{"introduction": "Intro", "conclusion": "End"}'

    monkeypatch.setattr(llms, "create_chat_completion", fake_completion)
    result = await llms.call_model([{"role": "user", "content": "Write it"}], "gpt-5.4", response_format="json")

    cfg = Config()
    assert seen["max_tokens"] == cfg.smart_token_limit
    assert seen["reasoning_effort"] == cfg.reasoning_effort
    assert result == {"introduction": "Intro", "conclusion": "End"}


@pytest.mark.asyncio
async def test_writer_explains_an_empty_model_answer(monkeypatch):
    from multi_agents.agents import writer as writer_module

    async def nothing(*args, **kwargs):
        return None

    monkeypatch.setattr(writer_module, "call_model", nothing)
    agent = writer_module.WriterAgent()
    state = {"title": "Heat", "research_data": [], "task": {"model": "gpt-5.4", "verbose": False}}
    with pytest.raises(RuntimeError, match="returned no introduction and conclusion"):
        await agent.run(state)

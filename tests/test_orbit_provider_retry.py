"""Retry only transient failures; do not amplify credential or quota failures."""
from unittest.mock import AsyncMock, MagicMock, patch
import pytest
from gpt_researcher.utils.llm import create_chat_completion


@pytest.mark.asyncio
@pytest.mark.parametrize('message', ['invalid api key', 'quota exhausted', 'rate limit reached', 'invalid model'])
async def test_permanent_provider_error_is_not_retried(message):
    provider = MagicMock()
    provider.get_chat_response = AsyncMock(side_effect=ValueError(message))
    with patch('gpt_researcher.utils.llm.get_llm', return_value=provider), patch('gpt_researcher.utils.llm.asyncio.sleep', new_callable=AsyncMock) as sleep:
        with pytest.raises(ValueError):
            await create_chat_completion(messages=[], model='test', llm_provider='test')
    assert provider.get_chat_response.call_count == 1
    sleep.assert_not_called()


@pytest.mark.asyncio
async def test_provider_timeout_has_bounded_backoff():
    provider = MagicMock()
    provider.get_chat_response = AsyncMock(side_effect=[TimeoutError(), 'result'])
    with patch('gpt_researcher.utils.llm.get_llm', return_value=provider), patch('gpt_researcher.utils.llm.asyncio.sleep', new_callable=AsyncMock) as sleep:
        assert await create_chat_completion(messages=[], model='test', llm_provider='test') == 'result'
    assert provider.get_chat_response.call_count == 2
    sleep.assert_awaited_once_with(1)


@pytest.mark.asyncio
@pytest.mark.parametrize('delivered', [False, True])
async def test_stream_retries_service_unavailable_only_before_report_text(delivered):
    class ServiceUnavailable(Exception):
        code = 503

    websocket = MagicMock(send_json=AsyncMock())
    calls = 0

    async def completion(messages, stream, socket, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 1:
            if delivered:
                await socket.send_json({'type':'report','output':'Already delivered'})
            raise ServiceUnavailable()
        return 'Recovered'

    provider = MagicMock(get_chat_response=completion)
    with patch('gpt_researcher.utils.llm.get_llm', return_value=provider), patch('gpt_researcher.utils.llm.asyncio.sleep', new_callable=AsyncMock):
        request = create_chat_completion(messages=[], model='test', llm_provider='test', stream=True, websocket=websocket)
        if delivered:
            with pytest.raises(ServiceUnavailable):
                await request
        else:
            assert await request == 'Recovered'
    assert calls == (1 if delivered else 2)

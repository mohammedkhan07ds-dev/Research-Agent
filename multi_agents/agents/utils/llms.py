import logging
import os

import json_repair
from langchain_community.adapters.openai import convert_openai_messages
from langchain_core.utils.json import parse_json_markdown

from gpt_researcher.config.config import Config
from gpt_researcher.utils.llm import create_chat_completion


async def call_model(
    prompt: list,
    model: str,
    response_format: str | None = None,
):

    cfg = Config()
    lc_messages = convert_openai_messages(prompt)

    provider = cfg.strategic_llm_provider if model == cfg.strategic_llm_model else cfg.smart_llm_provider
    request = dict(
        messages=lc_messages,
        temperature=0,
        max_tokens=cfg.smart_token_limit,
        reasoning_effort=cfg.reasoning_effort,
    )
    try:
        response = await create_chat_completion(model=model, llm_provider=provider, llm_kwargs=cfg.llm_kwargs, **request)
    except Exception as exc:
        status = getattr(exc, 'status_code', None) or getattr(getattr(exc, 'response', None), 'status_code', None)
        transient = isinstance(exc, (TimeoutError, ConnectionError)) or status in (408, 500, 502, 503, 504)
        fallback = os.getenv('ORBIT_MULTI_AGENT_FALLBACK_LLM')
        if not (transient and fallback):
            raise
        fallback_provider, fallback_model = Config.parse_llm(fallback)
        keys = {'google_genai':'GOOGLE_API_KEY', 'groq':'GROQ_API_KEY'}
        if (fallback_provider, fallback_model) == (provider, model) or not fallback_model or not os.getenv(keys.get(fallback_provider, '')):
            raise
        logging.getLogger(__name__).warning('Using configured multi-agent fallback after %s', type(exc).__name__)
        response = await create_chat_completion(model=fallback_model, llm_provider=fallback_provider, **request)
    if response_format == "json":
        return parse_json_markdown(response, parser=json_repair.loads)
    return response

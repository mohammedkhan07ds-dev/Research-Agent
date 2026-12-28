from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from gpt_researcher.skills.context_manager import ContextManager


@pytest.mark.asyncio
@pytest.mark.parametrize("first", [["best", "next"], ["next", "best"]])
@pytest.mark.parametrize("max_results", [1, 3, 10])
async def test_written_context_keeps_retrieval_rank(first, max_results):
    manager = ContextManager(SimpleNamespace(kwargs={}))
    retrieve = AsyncMock(side_effect=[first, ["next", "shared", "last"]])
    manager._ContextManager__get_similar_written_contents_by_query = retrieve

    result = await manager.get_similar_written_contents_by_draft_section_titles(
        "current section", ["draft section"], [], max_results=max_results
    )

    assert result == [*first, "shared", "last"][:max_results]


@pytest.mark.asyncio
async def test_written_context_with_no_matches():
    manager = ContextManager(SimpleNamespace(kwargs={}))
    manager._ContextManager__get_similar_written_contents_by_query = AsyncMock(
        return_value=[]
    )

    assert await manager.get_similar_written_contents_by_draft_section_titles(
        "current section", [], []
    ) == []


@pytest.mark.asyncio
async def test_keyword_professional_context_never_loads_embedding_provider():
    embeddings = AsyncMock(side_effect=AssertionError('keyword mode must not request embeddings'))
    manager = ContextManager(SimpleNamespace(
        cfg=SimpleNamespace(context_filter='keyword'),
        memory=SimpleNamespace(get_embeddings=embeddings),
        kwargs={}, verbose=False,
    ))
    results = await manager.get_similar_written_contents_by_draft_section_titles(
        "solar panel efficiency", [], [{"section_title":"Solar panels", "written_content":"Solar panel efficiency depends on temperature."}]
    )
    assert results
    embeddings.assert_not_called()

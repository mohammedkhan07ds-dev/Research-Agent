import hashlib
import time
from pathlib import Path
from fastapi import WebSocket
from typing import Any

from gpt_researcher import GPTResearcher
from gpt_researcher.utils.enum import ReportType
from multi_agents.workflow_errors import WorkflowStageError


class BasicReport:
    def __init__(
        self,
        query: str,
        query_domains: list,
        report_type: str,
        report_source: str,
        source_urls,
        document_urls,
        tone: Any,
        config_path: str,
        websocket: WebSocket,
        headers=None,
        mcp_configs=None,
        mcp_strategy=None,
        max_search_results=None,
    ):
        self.query = query
        self.query_domains = query_domains
        self.report_type = report_type
        self.report_source = report_source
        self.source_urls = source_urls
        self.document_urls = document_urls
        self.tone = tone
        self.config_path = config_path
        self.websocket = websocket
        self.headers = headers or {}
        
        # Generate a unique research ID for this report
        self.research_id = self._generate_research_id(query)

        # Initialize researcher with optional MCP parameters
        gpt_researcher_params = {
            "query": self.query,
            "query_domains": self.query_domains,
            "report_type": self.report_type,
            "report_source": self.report_source,
            "source_urls": self.source_urls,
            "document_urls": self.document_urls,
            "tone": self.tone,
            "config_path": self.config_path,
            "websocket": self.websocket,
            "headers": self.headers,
        }

        # Add MCP parameters if provided
        if mcp_configs is not None:
            gpt_researcher_params["mcp_configs"] = mcp_configs
        if mcp_strategy is not None:
            gpt_researcher_params["mcp_strategy"] = mcp_strategy

        self.gpt_researcher = GPTResearcher(**gpt_researcher_params)

        # Override max_search_results_per_query if provided by user
        if max_search_results is not None:
            self.gpt_researcher.cfg.max_search_results_per_query = int(max_search_results)

    def _generate_research_id(self, query: str) -> str:
        """Generate a unique research ID from query and timestamp."""
        timestamp = str(int(time.time()))
        query_hash = hashlib.md5(query.encode()).hexdigest()[:8]
        return f"research_{timestamp}_{query_hash}"

    async def run(self):
        await self.gpt_researcher.conduct_research()
        quick_profile = Path(getattr(self, 'config_path', None) or 'default').parts[-2:] == ('orbit_profiles', 'quick.json')
        if self.report_type != ReportType.DeepResearch.value and not quick_profile:
            return await self.gpt_researcher.write_report()
        context = self.gpt_researcher.context
        if quick_profile and isinstance(context, list):
            context = '\n\n'.join(item[:8000] for item in context[:6] if isinstance(item,str))
        if self.websocket and isinstance(context, str) and context.strip():
            await self.websocket.send_json({
                'type':'research_checkpoint',
                'output':'# Collected evidence notes\n\n' + context[:155000],
            })
        try:
            return await self.gpt_researcher.write_report(stream_report=False)
        except Exception as exc:
            raise WorkflowStageError('synthesis') from exc

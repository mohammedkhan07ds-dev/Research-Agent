import asyncio
import hashlib
import logging
import time
from typing import List, Dict, Set, Optional, Any
from fastapi import WebSocket

from gpt_researcher import GPTResearcher
from backend.server.provider_failure import provider_failure
from multi_agents.workflow_errors import WorkflowStageError

logger = logging.getLogger(__name__)


class DetailedReport:
    def __init__(
        self,
        query: str,
        report_type: str,
        report_source: str,
        source_urls: List[str] = [],
        document_urls: List[str] = [],
        query_domains: List[str] = [],
        config_path: str = None,
        tone: Any = "",
        websocket: WebSocket = None,
        subtopics: List[Dict] = [],
        headers: Optional[Dict] = None,
        complement_source_urls: bool = False,
        mcp_configs=None,
        mcp_strategy=None,
        max_search_results=None,
    ):
        self.query = query
        self.report_type = report_type
        self.report_source = report_source
        self.source_urls = source_urls
        self.document_urls = document_urls
        self.query_domains = query_domains
        self.config_path = config_path
        self.tone = tone
        self.websocket = websocket
        self.subtopics = subtopics
        self.headers = headers or {}
        self.complement_source_urls = complement_source_urls
        self.max_search_results = max_search_results
        
        # Generate a unique research ID for this report
        self.research_id = self._generate_research_id(query)
        
        # Initialize researcher with optional MCP parameters
        gpt_researcher_params = {
            "query": self.query,
            "query_domains": self.query_domains,
            "report_type": "research_report",
            "report_source": self.report_source,
            "source_urls": self.source_urls,
            "document_urls": self.document_urls,
            "config_path": self.config_path,
            "tone": self.tone,
            "websocket": self.websocket,
            "headers": self.headers,
            "complement_source_urls": self.complement_source_urls,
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
        self.existing_headers: List[Dict] = []
        self.global_written_sections: List[str] = []
        self.failed_sections = 0
        self.global_urls: Set[str] = set(
            self.source_urls) if self.source_urls else set()

    def _generate_research_id(self, query: str) -> str:
        """Generate a unique research ID from query and timestamp."""
        timestamp = str(int(time.time()))
        query_hash = hashlib.md5(query.encode()).hexdigest()[:8]
        return f"detailed_{timestamp}_{query_hash}"

    async def run(self) -> str:
        async def at_stage(stage, operation, *args):
            if self.websocket:
                await self.websocket.send_json({'type':'logs','content':'professional_stage',
                                                'output':stage.replace('_',' ').capitalize()})
            try:
                return await operation(*args)
            except Exception as exc:
                raise WorkflowStageError(stage) from exc

        await at_stage('evidence_collection', self._initial_research)
        subtopics = await at_stage('section_planning', self._get_all_subtopics)
        report_introduction = await at_stage('introduction', self.gpt_researcher.write_introduction)
        _, report_body = await at_stage('section_writing', self._generate_subtopic_reports, subtopics)
        if not report_body.strip():
            raise ValueError("Professional research produced no usable sections")
        if self.websocket:
            await self.websocket.send_json({'type':'research_checkpoint',
                'output':(report_introduction + '\n\n' + report_body)[:160000]})
        self.gpt_researcher.visited_urls.update(self.global_urls)
        report = await at_stage('synthesis', self._construct_detailed_report, report_introduction, report_body)
        return report

    async def _initial_research(self) -> None:
        await self.gpt_researcher.conduct_research()
        self.global_urls = self.gpt_researcher.visited_urls

    async def _get_all_subtopics(self) -> List[Dict]:
        subtopics_data = await self.gpt_researcher.get_subtopics()

        all_subtopics = []
        if subtopics_data and subtopics_data.subtopics:
            for subtopic in subtopics_data.subtopics:
                all_subtopics.append({"task": subtopic.task})
        else:
            print(f"Unexpected subtopics data format: {subtopics_data}")

        return all_subtopics

    async def _generate_subtopic_reports(self, subtopics: List[Dict]) -> tuple:
        subtopic_reports = []
        subtopics_report_body = ""

        # Research is independent per subtopic, but each write must see the sections written before it :-)
        tasks = [asyncio.create_task(self._research_subtopic(subtopic)) for subtopic in subtopics]
        try:
            researched = await asyncio.gather(*tasks, return_exceptions=True)
        except BaseException:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            raise

        failures = []
        for index, (subtopic, prepared) in enumerate(zip(subtopics, researched), start=1):
            stage = 'section_evidence' if isinstance(prepared, BaseException) else 'section_writing'
            try:
                if isinstance(prepared, BaseException):
                    raise prepared
                result = await self._write_subtopic_report(subtopic, *prepared)
                content = result["report"]
                if not isinstance(content, str) or not content.strip() or 'could not gather any source material' in content.lower():
                    raise ValueError('Professional section produced no usable report')
                subtopic_reports.append(result)
                subtopics_report_body += f"\n\n\n{content}"
            except Exception as exc:
                logger.warning('Professional section %s failed (%s)', index, type(exc).__name__)
                failures.append(exc)
                if self.websocket:
                    category, status = provider_failure(exc)
                    await self.websocket.send_json({
                        'type':'logs','content':'professional_section_issue',
                        'output':f'Section {index} stopped during {stage.replace("_"," ")} ({category.replace("_"," ")}).',
                        'metadata':{'stage':stage,'category':category,'http_status':status,
                                    'exception_type':type(exc).__name__,
                                    'provider':getattr(exc,'orbit_provider_type',None),
                                    'model':getattr(exc,'orbit_model',None)},
                    })
            else:
                if self.websocket:
                    await self.websocket.send_json({'type':'research_checkpoint',
                        'output':'# Collected research sections\n' + subtopics_report_body[:155000]})
        self.failed_sections = len(failures)
        if failures and not subtopic_reports:
            raise failures[0]

        return subtopic_reports, subtopics_report_body

    async def _research_subtopic(self, subtopic: Dict) -> tuple:
        current_subtopic_task = subtopic.get("task")
        subtopic_assistant = GPTResearcher(
            query=current_subtopic_task,
            query_domains=self.query_domains,
            report_type="subtopic_report",
            report_source=self.report_source,
            websocket=self.websocket,
            headers=self.headers,
            parent_query=self.query,
            subtopics=self.subtopics,
            visited_urls=self.global_urls,
            agent=self.gpt_researcher.agent,
            role=self.gpt_researcher.role,
            tone=self.tone,
            complement_source_urls=self.complement_source_urls,
            source_urls=self.source_urls,
            document_urls=self.document_urls,
            config_path=self.config_path,
            # Propagate MCP configuration so follow-up researchers can use MCP
            mcp_configs=self.gpt_researcher.mcp_configs,
            mcp_strategy=self.gpt_researcher.mcp_strategy
        )

        # Propagate max_search_results override to subtopic researcher
        if self.max_search_results is not None:
            subtopic_assistant.cfg.max_search_results_per_query = int(self.max_search_results)

        await subtopic_assistant.conduct_research()
        # Preserve child evidence in the result returned to the owning worker,
        # including when the subsequent section synthesis cannot finish.
        evidence = getattr(subtopic_assistant, 'get_research_sources', lambda: [])()
        if evidence:
            self.gpt_researcher.add_research_sources(evidence)
        self.global_urls.update(subtopic_assistant.visited_urls)
        if self.websocket:
            rows = [{k: str(row.get(k) or '')[:1500] for k in ('url', 'href', 'title', 'content', 'raw_content')}
                    for row in evidence if isinstance(row, dict)]
            rows.extend({'url': url} for url in subtopic_assistant.visited_urls)
            await self.websocket.send_json({'type': 'sources', 'metadata': rows})

        draft_section_titles = await subtopic_assistant.get_draft_section_titles(current_subtopic_task)

        # get_draft_section_titles() returns the markdown split into lines. :-)
        if isinstance(draft_section_titles, (list, tuple)):
            draft_section_titles = "\n".join(str(title) for title in draft_section_titles)
        elif not isinstance(draft_section_titles, str):
            draft_section_titles = str(draft_section_titles)

        parse_draft_section_titles = self.gpt_researcher.extract_headers(draft_section_titles)
        parse_draft_section_titles_text = [header.get(
            "text", "") for header in parse_draft_section_titles]

        return subtopic_assistant, parse_draft_section_titles_text

    async def _write_subtopic_report(
        self, subtopic: Dict, subtopic_assistant: GPTResearcher, draft_section_titles: List[str]
    ) -> Dict[str, str]:
        current_subtopic_task = subtopic.get("task")
        relevant_contents = await subtopic_assistant.get_similar_written_contents_by_draft_section_titles(
            current_subtopic_task, draft_section_titles, self.global_written_sections
        )

        # Write subtopic report (images are pre-generated at the main research level)
        subtopic_report = await subtopic_assistant.write_report(
            existing_headers=self.existing_headers,
            relevant_written_contents=relevant_contents,
        )

        self.gpt_researcher.add_costs(subtopic_assistant.get_costs())
        self.global_written_sections.extend(self.gpt_researcher.extract_sections(subtopic_report))
        self.global_urls.update(subtopic_assistant.visited_urls)

        self.existing_headers.append({
            "subtopic task": current_subtopic_task,
            "headers": self.gpt_researcher.extract_headers(subtopic_report),
        })

        return {"topic": subtopic, "report": subtopic_report}

    async def _construct_detailed_report(self, introduction: str, report_body: str) -> str:
        toc = self.gpt_researcher.table_of_contents(report_body)
        conclusion = await self.gpt_researcher.write_report_conclusion(report_body)
        conclusion_with_references = self.gpt_researcher.add_references(
            conclusion, self.gpt_researcher.visited_urls)
        report = f"{introduction}\n\n{toc}\n\n{report_body}\n\n{conclusion_with_references}"
        
        # Note: Images are now pre-generated during conduct_research() and embedded during write_report()
        return report

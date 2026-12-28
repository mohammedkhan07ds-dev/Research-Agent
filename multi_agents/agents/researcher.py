from gpt_researcher import GPTResearcher
from .utils.views import print_agent_output
from ..workflow_errors import WorkflowStageError


class ResearchAgent:
    def __init__(self, websocket=None, stream_output=None, tone=None, headers=None):
        self.websocket = websocket
        self.stream_output = stream_output
        self.headers = headers or {}
        self.tone = tone

    async def research(self, query: str, research_report: str = "research_report",
                       parent_query: str = "", verbose=True, source="web", tone=None, headers=None,
                       existing_headers=None):
        # Initialize the researcher
        researcher = GPTResearcher(query=query, report_type=research_report, parent_query=parent_query,
                                   verbose=verbose, report_source=source, tone=tone, websocket=self.websocket, headers=self.headers)
        # Conduct research on the given query
        try:
            await researcher.conduct_research()
        except Exception as exc:
            raise WorkflowStageError('initial_evidence' if not parent_query else 'section_evidence') from exc
        # The workflow returns text rather than the researcher object. Forward
        # actual evidence before synthesis so the owning workspace can validate
        # citations and keep sources even when writing fails.
        if self.websocket:
            evidence = [{k: str(row.get(k) or '')[:1500] for k in ('url', 'href', 'title', 'content', 'raw_content')}
                        for row in getattr(researcher, 'get_research_sources', lambda: [])() if isinstance(row, dict)]
            evidence.extend({'url': url} for url in getattr(researcher, 'get_source_urls', lambda: [])())
            await self.websocket.send_json({'type': 'sources', 'metadata': evidence})
        # Write the report
        try:
            report = await researcher.write_report(existing_headers=existing_headers or [], stream_report=False)
        except Exception as exc:
            raise WorkflowStageError('initial_synthesis' if not parent_query else 'section_synthesis') from exc

        return report

    async def run_subtopic_research(self, parent_query: str, subtopic: str, verbose: bool = True, source="web",
                                    headers=None, sibling_sections=None):
        existing_headers = [
            {"subtopic task": section, "note": "covered by another section of this report"}
            for section in (sibling_sections or [])
        ]
        report = await self.research(parent_query=parent_query, query=subtopic,
                                     research_report="subtopic_report", verbose=verbose, source=source, tone=self.tone, headers=None,
                                     existing_headers=existing_headers)
        return {subtopic: report}

    async def run_initial_research(self, research_state: dict):
        task = research_state.get("task")
        query = task.get("query")
        source = task.get("source", "web")

        if self.websocket and self.stream_output:
            await self.stream_output("logs", "initial_research", f"Running initial research on the following query: {query}", self.websocket)
        else:
            print_agent_output(f"Running initial research on the following query: {query}", agent="RESEARCHER")
        report = await self.research(query=query, verbose=task.get("verbose"),
                                     source=source, tone=self.tone, headers=self.headers)
        if not isinstance(report, str) or not report.strip() or 'could not gather any source material' in report.lower():
            raise ValueError('Multi-Agent initial research produced no usable evidence')
        if self.websocket:
            await self.websocket.send_json({'type':'research_checkpoint','output':report[:160000]})
        return {"task": task, "initial_research": report}

    async def run_depth_research(self, draft_state: dict):
        task = draft_state.get("task")
        topic = draft_state.get("topic")
        parent_query = task.get("query")
        source = task.get("source", "web")
        verbose = task.get("verbose")
        if self.websocket and self.stream_output:
            await self.stream_output("logs", "depth_research", f"Running in depth research on the following report topic: {topic}", self.websocket)
        else:
            print_agent_output(f"Running in depth research on the following report topic: {topic}", agent="RESEARCHER")
        research_draft = await self.run_subtopic_research(parent_query=parent_query, subtopic=topic,
                                                          verbose=verbose, source=source, headers=self.headers,
                                                          sibling_sections=draft_state.get("sibling_sections"))
        return {"draft": research_draft}

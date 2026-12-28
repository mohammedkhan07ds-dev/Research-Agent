import os
import logging
import time
import datetime
from langgraph.graph import StateGraph, END
# from langgraph.checkpoint.memory import MemorySaver
from .utils.views import print_agent_output
from ..memory.research import ResearchState
from ..workflow_errors import WorkflowStageError
from .utils.utils import sanitize_filename
from .plan_review import (
    DEFAULT_MAX_PLAN_REVISIONS,
    route_human_feedback,
)
from .fact_review import (
    DEFAULT_MAX_FACT_CHECK_REVISIONS,
    MaxFactCheckRevisionsExceededError,
    route_fact_check,
)

# Import agent classes
from . import \
    WriterAgent, \
    EditorAgent, \
    PublisherAgent, \
    ResearchAgent, \
    HumanAgent, \
    FactCheckerAgent, \
    VisualizerAgent


class ChiefEditorAgent:
    """Agent responsible for managing and coordinating editing tasks."""

    def __init__(self, task: dict, websocket=None, stream_output=None, tone=None, headers=None):
        self.task = task
        self.websocket = websocket
        self.stream_output = stream_output
        self.headers = headers or {}
        self.tone = tone
        self.task_id = self._generate_task_id()
        self.output_dir = self._create_output_directory()

    def _generate_task_id(self):
        # Currently time based, but can be any unique identifier
        return int(time.time())

    def _create_output_directory(self):
        output_dir = "./outputs/" + \
            sanitize_filename(
                f"run_{self.task_id}_{self.task.get('query')[0:40].strip()}")

        os.makedirs(output_dir, exist_ok=True)
        return output_dir

    def _initialize_agents(self):
        return {
            "writer": WriterAgent(self.websocket, self.stream_output, self.headers),
            "editor": EditorAgent(self.websocket, self.stream_output, self.tone, self.headers),
            "research": ResearchAgent(self.websocket, self.stream_output, self.tone, self.headers),
            "publisher": PublisherAgent(self.output_dir, self.websocket, self.stream_output, self.headers),
            "human": HumanAgent(self.websocket, self.stream_output, self.headers),
            "fact_checker": FactCheckerAgent(self.websocket, self.stream_output, self.headers),
            "visualizer": VisualizerAgent(self.websocket, self.stream_output, self.headers)
        }

    def _create_workflow(self, agents):
        workflow = StateGraph(ResearchState)

        # Add nodes for each agent
        workflow.add_node("browser", self._stage("initial_research", agents["research"].run_initial_research))
        workflow.add_node("planner", self._stage("planning", agents["editor"].plan_research))
        workflow.add_node("researcher", self._stage("section_research", agents["editor"].run_parallel_research))
        workflow.add_node("writer", self._stage("synthesis", agents["writer"].run))
        workflow.add_node("fact_checker", self._stage("verification", agents["fact_checker"].run))
        workflow.add_node("visualizer", self._stage("visualization", agents["visualizer"].run))
        workflow.add_node("publisher", self._stage("publication", agents["publisher"].run))
        workflow.add_node("human", self._stage("plan_review", agents["human"].review_plan))

        # Add edges
        self._add_workflow_edges(workflow)

        return workflow

    def _stage(self, stage, handler):
        async def invoke(state):
            started = time.monotonic()
            if self.websocket:
                await self.websocket.send_json({'type':'logs', 'content':'multi_agent_stage',
                                                'output':stage.replace('_', ' ').capitalize()})
                if stage == 'synthesis' and state.get('research_data'):
                    parts = []
                    for draft in state['research_data']:
                        values = draft.values() if isinstance(draft, dict) else [draft]
                        parts.extend(value for value in values if isinstance(value, str) and value.strip())
                    if parts:
                        await self.websocket.send_json({'type':'research_checkpoint',
                            'output':'# Collected research sections\n\n' + '\n\n'.join(parts)[:160000]})
            try:
                return await handler(state)
            except Exception as exc:
                logging.getLogger(__name__).warning('Multi-Agent stage=%s elapsed=%.2fs exception=%s',
                                                     stage, time.monotonic()-started, type(exc).__name__)
                raise WorkflowStageError(stage) from exc
        return invoke

    def _add_workflow_edges(self, workflow):
        workflow.add_edge('browser', 'planner')
        workflow.add_edge('planner', 'human')
        workflow.add_edge('researcher', 'writer')
        workflow.add_edge('writer', 'fact_checker')
        workflow.add_edge('visualizer', 'publisher')
        workflow.set_entry_point("browser")
        workflow.add_edge('publisher', END)

        # Human loop: exact "no" approval (human agent) + bounded plan revisions
        # via plan_review.route_human_feedback (task.max_plan_revisions).
        workflow.add_conditional_edges(
            'human',
            self._route_human_feedback,
            {"accept": "researcher", "revise": "planner"},
        )

        # Fact-checker loop — bounded via task.max_fact_check_revisions
        workflow.add_conditional_edges(
            'fact_checker',
            self._route_fact_check,
            {"accept": "visualizer", "revise": "writer"}
        )

    def _route_human_feedback(self, review):
        """Route human plan feedback; force-accept after max_plan_revisions.

        ``route_human_feedback`` raises when the configured ceiling is exceeded.
        For the graph edge we treat that as accept so the run proceeds to
        research instead of dying at LangGraph's default recursion_limit.
        """
        from .plan_review import MaxPlanRevisionsExceededError

        max_plan_revisions = self.task.get(
            "max_plan_revisions", DEFAULT_MAX_PLAN_REVISIONS)
        try:
            return route_human_feedback(review, max_plan_revisions)
        except MaxPlanRevisionsExceededError:
            return "accept"

    def _route_fact_check(self, state):
        """Route fact-check results; force-accept once the ceiling is passed.

        ``route_fact_check`` raises when max_fact_check_revisions is exceeded.
        As with the human loop, the edge treats that as accept so the run
        proceeds instead of dying at LangGraph's recursion_limit.
        """
        max_fact_check_revisions = self.task.get(
            "max_fact_check_revisions", DEFAULT_MAX_FACT_CHECK_REVISIONS)
        try:
            return route_fact_check(state, max_fact_check_revisions)
        except MaxFactCheckRevisionsExceededError:
            return "accept"

    def init_research_team(self):
        """Initialize and create a workflow for the research team."""
        agents = self._initialize_agents()
        return self._create_workflow(agents)

    async def _log_research_start(self):
        message = f"Starting the research process for query '{self.task.get('query')}'..."
        if self.websocket and self.stream_output:
            await self.stream_output("logs", "starting_research", message, self.websocket)
        else:
            print_agent_output(message, "MASTER")

    async def run_research_task(self, task_id=None):
        """
        Run a research task with the initialized research team.

        Args:
            task_id (optional): The ID of the task to run.

        Returns:
            The result of the research task.
        """
        research_team = self.init_research_team()
        chain = research_team.compile()

        await self._log_research_start()

        config = {
            "configurable": {
                "thread_id": task_id,
                "thread_ts": datetime.datetime.utcnow()
            }
        }

        result = await chain.ainvoke({"task": self.task}, config=config)
        return result

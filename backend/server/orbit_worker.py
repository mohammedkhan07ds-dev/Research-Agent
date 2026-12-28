"""One private research process. Reuses run_agent; never shares another user's DOC_PATH."""
import asyncio,json,os,sys
from threading import Lock
from types import SimpleNamespace
from backend.server.provider_failure import provider_failure

async def main():
    protocol=sys.stdout
    sys.stdout=sys.stderr
    job=json.loads(sys.stdin.readline())
    async def emit(event):
        protocol.write(json.dumps(event,ensure_ascii=True)+'\n');protocol.flush()
    class Bridge:
        state=SimpleNamespace(human_feedback=asyncio.Queue())
        async def send_json(self,event):await emit({'kind':'event','event':event})
    usage={'model_requests_observed':None,'search_requests_observed':None,'input_tokens':None,'output_tokens':None,'provider_cost':None}
    # Count attempted provider calls, including failed calls and retries.
    model_budget = min(100, max(1, int(os.getenv('ORBIT_WORKER_MODEL_BUDGET', '100'))))
    search_budget = min(100, max(1, int(os.getenv('ORBIT_WORKER_SEARCH_BUDGET', '100'))))
    from gpt_researcher.llm_provider.generic.base import GenericLLMProvider
    from gpt_researcher.utils.llm import outline_request_budget
    original_response=GenericLLMProvider.get_chat_response
    def reserve_model_request():
        if (usage['model_requests_observed'] or 0) >= model_budget:
            raise RuntimeError('Research model request budget exhausted')
        usage['model_requests_observed']=(usage['model_requests_observed'] or 0)+1

    outline_request_budget.set(reserve_model_request)
    async def counted_response(self,*args,**kwargs):
        reserve_model_request()
        try:
            result=await original_response(self,*args,**kwargs)
        except Exception as exc:
            exc.orbit_provider_type = type(self.llm).__name__
            model = getattr(self.llm,'model',None) or getattr(self.llm,'model_name',None)
            exc.orbit_model = model if isinstance(model, str) else None
            raise
        metadata=getattr(self,'last_usage_metadata',None) or {}
        for field in ('input_tokens','output_tokens'):
            value=metadata.get(field)
            if isinstance(value,(int,float)) and not isinstance(value,bool) and value>=0:usage[field]=(usage[field] or 0)+value
        return result
    GenericLLMProvider.get_chat_response=counted_response
    import requests
    original_request=requests.Session.request
    search_lock = Lock()
    def counted_request(self,method,url,*args,**kwargs):
        if str(url).split('?')[0].rstrip('/') in ('https://api.tavily.com/search','https://api.tavily.com/extract'):
            with search_lock:
                if (usage['search_requests_observed'] or 0) >= search_budget:
                    raise RuntimeError('Research search request budget exhausted')
                usage['search_requests_observed']=(usage['search_requests_observed'] or 0)+1
        return original_request(self,method,url,*args,**kwargs)
    requests.Session.request=counted_request
    from backend.server.websocket_manager import run_agent
    from gpt_researcher.utils.enum import Tone
    job['tone']=Tone[job['tone']];job['websocket']=Bridge()
    try:
        result=await run_agent(**job)
        report,researcher=result if isinstance(result,tuple) else (result,None)
        sources=[]
        if researcher:
            for value in getattr(researcher,'get_research_sources',lambda:[])() or []:
                if isinstance(value,dict):sources.append({k:str(value.get(k,'') or '')[:1500] for k in ('url','href','title','content','raw_content')})
        await emit({'kind':'result','report':report,'failed_sections':getattr(report,'failed_sections',0),'urls':researcher.get_source_urls() if researcher else [],'sources':sources,'images':researcher.get_research_images() if researcher else [],'observed_usage':usage})
    except Exception as exc:
        from multi_agents.workflow_errors import WorkflowStageError
        cause = exc
        stage = None
        while isinstance(cause, WorkflowStageError):
            stage = cause.stage
            if not cause.__cause__:
                break
            cause = cause.__cause__
        code, status = provider_failure(cause)
        if 'multi-agent planning received an invalid outline' in str(cause).lower():
            code = 'invalid_outline'
        await emit({'kind':'failure','code':code,'stage':stage,'exception_type':type(cause).__name__,
                    'http_status':status,'provider':getattr(cause,'orbit_provider_type',None),
                    'model':getattr(cause,'orbit_model',None),'observed_usage':usage})

if __name__=='__main__':asyncio.run(main())

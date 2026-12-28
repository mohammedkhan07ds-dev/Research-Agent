"""Subprocess boundary for concurrent tenant research; no shared environment mutation."""
import asyncio,json,logging,os,sys,uuid
import re
import shutil
from types import SimpleNamespace
from backend.server.orbit_workspace import workspace,SNAPSHOT,ROOT
from backend.server.orbit_guest import CURRENT_GUEST
from backend.server.provider_failure import WorkerResearchError

class WorkerStartError(RuntimeError):
    """The worker never started, so no providers could have been called."""


async def run_private_agent(**args):
    bridge=args.pop('websocket');args['tone']=args['tone'].name
    job=workspace()/'jobs'/uuid.uuid4().hex
    documents=SNAPSHOT.get() or job/'documents'
    guest=CURRENT_GUEST.get()
    if guest and args['report_source']!='web':
        documents=guest.directory/'documents'
    try:
        job.mkdir(parents=True)
        documents.mkdir(parents=True,exist_ok=True)
    except OSError as exc:
        await asyncio.to_thread(shutil.rmtree,job,ignore_errors=True)
        raise WorkerStartError('Research worker workspace is unavailable') from exc
    env=os.environ.copy()
    for key in tuple(env):
        if key.endswith('_DATABASE_URL'):
            env.pop(key)
    for private_key in ('SUPABASE_SERVICE_ROLE_KEY','SUPABASE_PUBLISHABLE_KEY','SUPABASE_ANON_KEY','ORBIT_COOKIE_SECRET'):env.pop(private_key,None)
    env['PYTHON_DOTENV_DISABLED'] = '1'
    env['ORBIT_SAFE_DOCUMENTS'] = '1'
    env['DOC_PATH']=str(documents);env['REPORT_SOURCE']=args['report_source'];env['PYTHONPATH']=str(ROOT);env['PYTHONUTF8']='1';env['LOG_DIR']=str(job/'logs')
    try:
        process=await asyncio.create_subprocess_exec(sys.executable,'-m','backend.server.orbit_worker',cwd=str(job),env=env,stdin=asyncio.subprocess.PIPE,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.DEVNULL,limit=8*1024*1024)
    except OSError as exc:
        await asyncio.to_thread(shutil.rmtree,job,ignore_errors=True)
        raise WorkerStartError('Research worker could not start') from exc
    result=None
    try:
        process.stdin.write((json.dumps(args)+'\n').encode());await process.stdin.drain();process.stdin.close()
        while True:
            line=await process.stdout.readline()
            if not line:break
            event=json.loads(line)
            if event['kind']=='event':await bridge.send_json(event['event'])
            elif event['kind']=='failure':
                if hasattr(bridge,'record'):bridge.record['observed_usage']=event.get('observed_usage')
                if hasattr(bridge,'record') and event.get('stage'):
                    bridge.record['failed_agent_stage'] = event['stage']
                record = getattr(bridge,'record',{})
                def safe_label(key):
                    value = event.get(key)
                    return value if isinstance(value,str) and re.fullmatch(r'[A-Za-z0-9_./:-]{1,100}',value) else '-'
                logging.getLogger(__name__).warning(
                    'Research worker reference=%s session=%s mode=%s stage=%s code=%s provider=%s model=%s http=%s exception=%s',
                    record.get('request_id'), record.get('id'), record.get('mode'), safe_label('stage'),
                    safe_label('code'), safe_label('provider'), safe_label('model'),
                    event.get('http_status') if isinstance(event.get('http_status'),int) else '-', safe_label('exception_type'))
                if event['code']=='invalid_outline':raise ValueError('Multi-agent planning received an invalid outline')
                raise WorkerResearchError(event)
            elif event['kind']=='result':result=event
        await process.wait()
        if not result or process.returncode:raise RuntimeError('Provider research process ended without a result')
        researcher=SimpleNamespace(observed_usage=result.get('observed_usage'),failed_sections=result.get('failed_sections',0),get_source_urls=lambda:result.get('urls',[]),get_research_sources=lambda:result.get('sources',[]),get_research_images=lambda:result.get('images',[]))
        return result['report'],researcher
    finally:
        if process.returncode is None:
            try:process.terminate()
            except ProcessLookupError:pass
            try:await asyncio.wait_for(process.wait(),5)
            except asyncio.TimeoutError:process.kill();await process.wait()
        await asyncio.to_thread(shutil.rmtree,job,ignore_errors=True)

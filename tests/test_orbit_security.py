"""Real JWT verification plus mocked Supabase API/RLS transport. No external services."""
import asyncio,json,time,uuid
from pathlib import Path
from urllib.parse import parse_qs,urlsplit
import jwt,pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.testclient import TestClient
from backend.server.orbit_auth import AuthService,Settings,AuthFailure,install_auth,CURRENT_USER
from backend.server.orbit_workspace import SupabaseReportStore,install_account,owned_path
from backend.server.orbit import install_orbit

A='11111111-1111-4111-8111-111111111111';B='22222222-2222-4222-8222-222222222222'

@pytest.fixture
def secured(monkeypatch,tmp_path):
    monkeypatch.setenv('SUPABASE_URL','https://project.supabase.co');monkeypatch.setenv('SUPABASE_PUBLISHABLE_KEY','sb_publishable_test')
    monkeypatch.setenv('APP_URL','http://127.0.0.1:8001');monkeypatch.setenv('APP_ENV','development');monkeypatch.setenv('ORBIT_AUTH_MODE','supabase');monkeypatch.setenv('ORBIT_COOKIE_SECRET','test-signing-material-'*3)
    monkeypatch.setenv('SUPABASE_SERVICE_ROLE_KEY','server-audit-fixture-only')
    key=ec.generate_private_key(ec.SECP256R1());jwk=jwt.algorithms.ECAlgorithm.to_jwk(key.public_key(),as_dict=True);jwk['kid']='test-key'
    service=AuthService(Settings());tokens={};records={A:{'a':{'id':'a','answer':'# A private report','status':'complete','events':[]}},B:{'b':{'id':'b','answer':'# B private report','status':'complete','events':[]}}};calls=[]
    def token(owner=A,**changes):
        claims={'sub':owner,'iss':'https://project.supabase.co/auth/v1','aud':'authenticated','iat':int(time.time())-1,'exp':int(time.time())+3600,'role':'authenticated','session_id':str(uuid.uuid4())};claims.update(changes)
        value=jwt.encode(claims,key,algorithm='ES256',headers={'kid':'test-key'});tokens[value]=owner;return value
    token_a=token(A);token_b=token(B)
    async def request(method,path,token=None,body=None,params=None,**kwargs):
        calls.append((method,path,token,body,params,kwargs));owner=tokens.get(token)
        if path=='/auth/v1/settings':return {'external':{'google':True}}
        if path.endswith('jwks.json'):return {'keys':[jwk]}
        if path=='/auth/v1/user':
            if not owner:raise AuthFailure(401)
            return {'id':owner,'email':'person@example.edu','email_confirmed_at':'2026-01-01T00:00:00Z'}
        if path=='/auth/v1/token':return {'access_token':token_a,'refresh_token':'private-refresh-fixture','user':{'id':A}}
        if path in ('/auth/v1/signup','/auth/v1/recover','/auth/v1/logout'):return {}
        if path=='/rest/v1/research_reports':
            assert params['owner_id']=='eq.'+owner
            identifier=params.get('legacy_id','eq.')[3:]
            return [({'id':str(uuid.uuid5(uuid.NAMESPACE_URL,owner+name))} if params.get('select')=='id' else {'payload':record}) for name,record in records[owner].items() if not identifier or name==identifier]
        if path=='/rest/v1/rpc/orbit_save_report':
            assert not kwargs.get('service');assert 'p_owner' not in body
            record=body['p_record'];records[owner][record['id']]=json.loads(json.dumps(record));return str(uuid.uuid4())
        if path=='/rest/v1/user_documents':return [{'id':str(uuid.uuid4()),'filename':'own.txt','storage_path':owner+'/documents/id/own.txt','size_bytes':5,'mime_type':'text/plain','sha256':None}]
        if path=='/rest/v1/profiles':return [{'id':owner,'full_name':'Test scholar'}] if method=='GET' else body
        if path=='/rest/v1/user_preferences':return [{'settings':{}}] if method=='GET' else body
        if path=='/rest/v1/subscriptions':return [{'plan':'free','status':'active','entitlements':{}}]
        if path=='/rest/v1/usage_events':
            if method=='POST':assert kwargs.get('service') is True;assert body['owner_id'] in (A,B)
            return []
        if path.startswith('/storage/'):return b'owned'
        raise AssertionError(path)
    monkeypatch.setattr(service.remote,'request',request)
    from backend.server import orbit,orbit_workspace
    monkeypatch.setattr(orbit,'ROOT',tmp_path);monkeypatch.setattr(orbit_workspace,'ROOT',tmp_path)
    app=FastAPI();install_auth(app,Path(__file__).resolve().parents[1],service);store=SupabaseReportStore(service);install_orbit(app,store);install_account(app,store)
    @app.get('/')
    async def home():return HTMLResponse('TZ Orbit')
    http=TestClient(app,base_url='http://127.0.0.1:8001');http.cookies.set('orbit_csrf','csrf-fixture')
    return http,service,token,token_a,token_b,records,calls

def signed_in(secured,which='a'):
    http=secured[0];http.cookies.set('orbit_access',secured[3 if which=='a' else 4]);return http

@pytest.mark.parametrize('path',['/api/nexus/reports','/api/account/profile','/api/nexus/documents','/outputs/private.pdf','/api/reports','/site/index.html'])
def test_unauthorized_private_routes_are_closed(secured,path):
    assert secured[0].get(path).status_code==401

def test_no_legacy_bypass_even_when_authenticated(secured):
    http=signed_in(secured)
    assert http.get('/outputs/guess.pdf').status_code==403
    assert http.get('/api/reports').status_code==403
    assert http.get('/nexus/index.html').status_code==403
    assert http.get('/api/health').json().keys()=={'status','configured','authentication_configured','local_development'}

@pytest.mark.parametrize('changes',[{'exp':1},{'aud':'anon'},{'iss':'https://evil.example/auth/v1'},{'role':'service_role'},{'is_anonymous':True}])
def test_expired_and_wrong_claims_rejected(secured,changes):
    http,service,make,*_=secured;http.cookies.set('orbit_access',make(**changes));assert http.get('/api/nexus/reports').status_code==401

def test_forged_signature_and_algorithms_rejected(secured):
    http=signed_in(secured);real=secured[3];header,body,signature=real.split('.');http.cookies.set('orbit_access',header+'.'+body+'.'+('A'*len(signature)));assert http.get('/api/nexus/reports').status_code==401
    fake=jwt.encode({'sub':A,'exp':int(time.time())+3600},key='',algorithm='none');http.cookies.set('orbit_access',fake);assert http.get('/api/nexus/reports').status_code==401

def test_a_cannot_read_b_reports_conversation_exports_or_documents(secured):
    http=signed_in(secured);headers={'X-Orbit-CSRF':'csrf-fixture','Origin':'http://127.0.0.1:8001'}
    assert [r['id'] for r in http.get('/api/nexus/reports').json()]==['a']
    for path in ['/api/nexus/reports/b','/api/nexus/reports/b/export/pdf']:
        assert http.get(path).status_code==404
    assert http.post('/api/nexus/reports/b/chat',json={'message':'Read private B'},headers=headers).status_code==404
    assert http.delete('/api/nexus/documents/b-private.txt',headers=headers).status_code==404
    assert http.get('/api/nexus/documents').json()==[{'name':'own.txt','size':5}]
    assert http.get('/api/nexus/documents/b-private.txt').status_code==404
    assert http.get('/api/nexus/documents/own.txt').content==b'owned'
    signed_in(secured,'b');assert [r['id'] for r in http.get('/api/nexus/reports').json()]==['b']

def test_csrf_cross_origin_and_privileged_fields_rejected(secured):
    http=signed_in(secured)
    assert http.put('/api/account/profile',json={}).status_code==403
    headers={'X-Orbit-CSRF':'csrf-fixture','Origin':'https://evil.example'}
    assert http.get('/api/nexus/reports',headers=headers).status_code==403
    headers['Origin']='http://127.0.0.1:8001'
    assert http.put('/api/account/profile',headers=headers,json={'owner_id':B,'full_name':'Spoof'}).status_code==422
    assert http.post('/api/account/subscriptions',headers=headers,json={'plan':'institution'}).status_code in (403,404,405)
    assert http.post('/api/account/usage',headers=headers,json={'owner_id':B}).status_code in (403,405)

def test_session_cookies_and_oauth_pkce_no_tokens_in_json(secured):
    http=secured[0];headers={'X-Orbit-CSRF':'csrf-fixture','Origin':'http://127.0.0.1:8001'}
    response=http.post('/api/auth/login',headers=headers,json={'email':'person@example.edu','password':'private-password-fixture','remember':True})
    assert response.status_code==200
    assert 'private-refresh-fixture' not in response.text
    assert any('HttpOnly' in value and 'orbit_refresh=' in value for value in response.headers.get_list('set-cookie'))
    oauth=http.post('/api/auth/oauth',headers=headers,json={'redirect_to':'https://evil.example'}).json()
    parsed=urlsplit(oauth['url']);params=parse_qs(parsed.query)
    assert parsed.hostname=='project.supabase.co';assert params['code_challenge_method']==['s256'];assert params['redirect_to'][0].startswith('http://127.0.0.1:8001/auth/callback?flow=')
    assert 'refresh_token' not in oauth['url'] and 'access_token' not in oauth['url']

def test_sign_in_reports_supabase_dns_failure_without_redirect(secured, monkeypatch):
    import socket
    import httpcore
    import httpx
    from backend.server.orbit_auth import Supabase

    http, service = secured[:2]
    original_client = httpx.AsyncClient

    def fail_lookup(request):
        try:
            try:
                raise socket.gaierror(11001, 'private resolver information')
            except socket.gaierror as error:
                raise httpcore.ConnectError(error)
        except httpcore.ConnectError as error:
            raise httpx.ConnectError('connection failed', request=request) from error

    transport = httpx.MockTransport(fail_lookup)
    monkeypatch.setattr(httpx, 'AsyncClient', lambda **kwargs: original_client(transport=transport, **kwargs))
    monkeypatch.setattr(service.remote, 'request', Supabase(service.settings).request)
    headers = {'X-Orbit-CSRF':'csrf-fixture', 'Origin':'http://127.0.0.1:8001'}
    email = {'email':'person@example.edu','password':'synthetic-password'}
    for path, body in (('/api/auth/login', email), ('/api/auth/oauth', {})):
        response = http.post(path, headers=headers, json=body)
        assert response.status_code == 503
        assert response.json()['error']['code'] == 'supabase_dns_unavailable'
        assert 'private resolver information' not in response.text
        assert 'url' not in response.json() and 'location' not in response.headers
        assert 'set-cookie' not in response.headers

def test_recovery_is_generic_and_password_requires_reauthentication(secured):
    http=signed_in(secured);headers={'X-Orbit-CSRF':'csrf-fixture','Origin':'http://127.0.0.1:8001'}
    one=http.post('/api/auth/recover',headers=headers,json={'email':'one@example.edu'}).json()
    two=http.post('/api/auth/recover',headers=headers,json={'email':'another@example.edu'}).json();assert one==two
    assert http.post('/api/auth/password',headers=headers,json={'password':'long-enough-new-password'}).status_code==403
    weak=http.post('/api/auth/password',headers=headers,json={'password':'tiny-secret'})
    assert weak.status_code==422 and 'tiny-secret' not in weak.text
    assert http.get('/auth/callback?code=unknown&flow=forged',follow_redirects=False).headers['location'].startswith('/auth/login?error=')

def test_unauthorized_and_wrong_origin_websockets_rejected(secured):
    from starlette.websockets import WebSocketDisconnect
    http=secured[0]
    with pytest.raises(WebSocketDisconnect):
        with http.websocket_connect('/ws/nexus',headers={'Origin':'http://127.0.0.1:8001'}):pass
    signed_in(secured)
    with pytest.raises(WebSocketDisconnect):
        with http.websocket_connect('/ws/nexus?access_token=ignored',headers={'Origin':'https://evil.example'}):pass

def test_report_persistence_uses_jwt_and_owner_scoped_storage(secured):
    service=secured[1];from backend.server.orbit_auth import UserSession
    identity=UserSession(A,'a@example.edu',secured[3],int(time.time())+3600,{})
    async def perform():
        reset=CURRENT_USER.set(identity)
        try:
            store=SupabaseReportStore(service);await store.upsert_report('new',{'id':'new','answer':'Saved','status':'complete'})
            assert (await store.get_report('new'))['answer']=='Saved'
            with pytest.raises(AuthFailure):owned_path(B+'/documents/private.txt')
            with pytest.raises(AuthFailure):owned_path(A+'/../other.txt')
        finally:CURRENT_USER.reset(reset)
    asyncio.run(perform())

def test_report_text_survives_artifact_upload_failure(secured,monkeypatch):
    from backend.server.orbit_auth import UserSession
    store=SupabaseReportStore(secured[1])
    async def failed_upload(report):
        raise AuthFailure(503,'storage_unavailable','Storage unavailable.')
    monkeypatch.setattr(store,'upload_artifacts',failed_upload)
    async def exercise():
        identity=UserSession(A,'a@example.edu',secured[3],int(time.time())+3600,{})
        reset=CURRENT_USER.set(identity)
        try:
            record={'id':'recovered','answer':'Collected findings','sources':{'https://example.org':{'title':'Source'}},'exports':{'pdf':'/outputs/local.pdf'}}
            with pytest.raises(AuthFailure):
                await store.upsert_report(record['id'],record)
            saved=secured[5][A]['recovered']
            assert saved['answer']==record['answer']
            assert saved['sources']==record['sources']
            assert saved['exports']=={}
            assert record['exports']=={'pdf':'/outputs/local.pdf'}
        finally:CURRENT_USER.reset(reset)
    asyncio.run(exercise())

@pytest.mark.parametrize('code',['PGRST202','PGRST205','42P01','42883'])
def test_missing_schema_is_not_reported_as_missing_private_record(secured,monkeypatch,code):
    import httpx
    from backend.server.orbit_auth import Supabase
    original_client=httpx.AsyncClient
    transport=httpx.MockTransport(lambda request:httpx.Response(404,json={'code':code}))
    monkeypatch.setattr(httpx,'AsyncClient',lambda **kwargs:original_client(transport=transport,**kwargs))
    async def exercise():
        with pytest.raises(AuthFailure) as failure:
            await Supabase(secured[1].settings).request('POST','/rest/v1/rpc/orbit_save_report',token=secured[3],body={})
        assert failure.value.status==503
        assert failure.value.code=='migration_required'
        with pytest.raises(AuthFailure) as private:
            await Supabase(secured[1].settings).request('GET','/storage/v1/object/authenticated/orbit-artifacts/missing',token=secured[3])
        assert private.value.status==404
        assert private.value.code=='resource_not_found'
    asyncio.run(exercise())

def test_profile_photo_upload_is_validated_and_bound_to_signed_in_owner(secured):
    from io import BytesIO
    from PIL import Image

    http = signed_in(secured, 'b')
    headers = {'X-Orbit-CSRF':'csrf-fixture','Origin':'http://127.0.0.1:8001'}
    endpoint = '/api/account/profile/photo'
    assert http.put(endpoint, headers=headers, content=b'<svg/>').status_code == 422
    assert http.put(endpoint, headers=headers, content=b'x' * 2_097_153).status_code == 413
    original = BytesIO()
    Image.new('RGB', (800, 400)).save(original, format='PNG')
    assert http.put(endpoint, headers=headers, content=original.getvalue()).status_code == 200
    upload = next(call for call in secured[6] if call[0] == 'POST' and 'orbit-profile-photos' in call[1])
    assert upload[1] == f'/storage/v1/object/orbit-profile-photos/{B}/profile.jpg'
    assert upload[2] == secured[4]
    assert upload[5]['mime'] == 'image/jpeg'
    with Image.open(BytesIO(upload[5]['raw'])) as saved:
        assert saved.format == 'JPEG'
        assert saved.size == (512,256)


def test_profile_validates_orcid_without_requiring_new_fields(secured):
    http = signed_in(secured)
    headers = {'X-Orbit-CSRF':'csrf-fixture','Origin':'http://127.0.0.1:8001'}
    assert http.put('/api/account/profile', headers=headers, json={'orcid':'0000-0002-1825-0098'}).status_code == 422
    assert http.put('/api/account/profile', headers=headers, json={'orcid':'0000-0002-1825-0097','biography':'Researcher'}).status_code == 200
    assert http.put('/api/account/profile', headers=headers, json={'full_name':'Scholar'}).status_code == 200
    assert 'orcid' not in secured[6][-1][3]


def test_storage_schema_ownership_and_server_only_entitlements():
    root=Path(__file__).resolve().parents[1]/'supabase/migrations'
    schema=(root/'0001_private_workspaces.sql').read_text(encoding='utf-8-sig');storage=(root/'0002_private_storage.sql').read_text(encoding='utf-8-sig');rpc=(root/'0003_atomic_report_persistence.sql').read_text(encoding='utf-8-sig')
    assert 'foreign key(report_id,owner_id)' in schema
    assert 'ownership cannot change' in schema
    assert "revoke all on public.%I from anon,authenticated" in schema
    assert "'orbit-documents',false" in storage and "'orbit-artifacts',false" in storage
    assert "(storage.foldername(name))[1]=(select auth.uid()::text)" in storage
    assert "current_user='service_role'" in rpc and 'ownership mismatch' in rpc


@pytest.mark.parametrize('mode', ['quick', 'deep', 'professional', 'multi_agent'])
def test_authenticated_research_is_owned_and_does_not_block_another_user(secured,monkeypatch,mode):
    from types import SimpleNamespace
    from backend.server import orbit_runner,orbit
    http=signed_in(secured)
    seen=[]
    async def runner(**kwargs):
        seen.append(CURRENT_USER.get().id)
        assert kwargs['report_type']==orbit.MODES[mode]['report_type']
        await kwargs['websocket'].send_json({'type':'report','output':'# Private result'})
        return '# Private result',SimpleNamespace(get_source_urls=lambda:['https://example.org/research'],get_research_images=lambda:[])
    async def exports(record):return {}
    monkeypatch.setattr(orbit_runner,'run_private_agent',runner);monkeypatch.setattr(orbit,'export_record',exports)
    headers={'Origin':'http://127.0.0.1:8001'}
    payload={'task':'A bounded research question','mode':mode,'request_id':str(uuid.uuid4())}
    with http.websocket_connect('/ws/orbit',headers=headers) as ws:
        ws.send_json(payload)
        events=[]
        for _ in range(20):
            event=ws.receive_json();events.append(event)
            if event['type']=='done':break
    assert events[-1]['record']['status']=='complete'
    assert seen==[A]
    identifier=events[-1]['record']['id'];assert identifier in secured[5][A]
    assert http.get('/api/orbit/reports/'+identifier).status_code==200
    assert http.get('/api/nexus/reports/'+identifier).status_code==200
    with http.websocket_connect('/ws/orbit',headers=headers) as ws:
        ws.send_json(payload)
        assert ws.receive_json()['error']['code']=='duplicate_research'
    assert seen==[A]
    signed_in(secured,'b');assert http.get('/api/orbit/reports/'+identifier).status_code==404


@pytest.mark.parametrize('mode', ['quick', 'deep', 'professional', 'multi_agent'])
def test_guest_research_is_private_and_exportable(secured, monkeypatch, tmp_path, mode):
    from backend.server import orbit, orbit_guest, orbit_runner

    http, service = secured[:2]
    service.settings.guests = True
    monkeypatch.setattr(orbit_guest, 'GUEST_ROOT', tmp_path / 'guests')
    calls = []

    async def runner(**kwargs):
        assert CURRENT_USER.get() is None
        assert orbit_guest.CURRENT_GUEST.get()
        calls.append(kwargs['report_type'])
        return '# Guest findings\n\nA temporary research report.', __import__('types').SimpleNamespace(get_source_urls=lambda:['https://example.org/research'],get_research_images=lambda:[])

    monkeypatch.setattr(orbit_runner, 'run_private_agent', runner)
    origin = str(http.base_url).rstrip('/')
    socket_url = 'ws://' + urlsplit(origin).netloc + '/ws/orbit'
    headers = {'Origin': origin, 'X-Orbit-CSRF':'csrf-fixture'}
    home = http.get('/')
    assert home.status_code == 200 and 'HttpOnly' in home.headers['set-cookie']
    guest_cookie = http.cookies['orbit_guest']
    assert http.get('/api/account/profile').status_code == 401
    assert http.get('/outputs/guess.pdf').status_code == 401
    assert http.get('/api/nexus/reports').status_code == 401
    assert http.post('/api/orbit/guest/import', headers=headers).status_code == 401
    if mode == 'quick':
        assert http.post('/api/orbit/documents', headers=headers, files={'file':('notes.txt','private notes')}).status_code == 200
        assert http.get('/api/orbit/documents/notes.txt').text == 'private notes'
    payload = {'task':'What is a bounded question?', 'mode':mode, 'request_id':str(uuid.uuid4())}
    with http.websocket_connect(socket_url, headers=headers) as ws:
        ws.send_json(payload)
        while (event := ws.receive_json())['type'] not in ('done','error'):
            pass
    assert event['type']=='done', event
    report = event['record']
    assert report['status']=='complete'
    report_url = '/api/orbit/reports/' + report['id']
    assert http.get(report_url).json()['answer']==report['answer']
    with http.websocket_connect(socket_url, headers=headers) as ws:
        ws.send_json(payload)
        assert ws.receive_json()['error']['code']=='duplicate_research'
    assert calls == [orbit.MODES[mode]['report_type']]
    assert not secured[6]
    if mode=='quick':
        assert http.get(report_url+'/export/pdf').content.startswith(b'%PDF')
        assert http.get(report_url+'/export/docx').content.startswith(b'PK')
    with TestClient(http.app, base_url=origin) as other:
        other.get('/')
        assert other.get(report_url).status_code == 404
        assert other.get(report_url+'/export/pdf').status_code == 404
        assert other.get('/api/orbit/documents/notes.txt').status_code == 404
        other.cookies.clear()
        other.cookies.set('orbit_guest', guest_cookie + 'invalid')
        assert other.get(report_url).status_code == 401
    if mode=='quick':
        signed_in(secured)
        assert http.get(report_url).status_code == 404
        assert http.post('/api/orbit/guest/import', headers=headers).json() == {'imported':1}
        assert http.post('/api/orbit/guest/import', headers=headers).json() == {'imported':0}
        assert http.get(report_url).status_code == 200
        signed_in(secured,'b')
        assert http.get(report_url).status_code == 404


def test_expired_guest_cleanup_keeps_live_workspaces(monkeypatch, tmp_path):
    from backend.server import orbit_guest

    monkeypatch.setattr(orbit_guest, 'GUEST_ROOT', tmp_path)
    guest = orbit_guest.GuestSession.create()
    guest.directory.mkdir()
    expired = orbit_guest.GuestSession(guest.id, int(time.time()) - 3600)
    expired.directory.mkdir()
    orbit_guest.GuestWorkspaces._remove_expired(time.time())
    assert guest.directory.exists() and not expired.directory.exists()


def test_guest_same_owner_concurrency_cancel_and_request_limit(secured, monkeypatch, tmp_path):
    from backend.server import orbit_guest, orbit_runner

    http, service = secured[:2]
    service.settings.guests = True
    monkeypatch.setattr(orbit_guest, 'GUEST_ROOT', tmp_path / 'guests')
    original_limit = service.limit

    def allow_one_run(key, maximum=30, seconds=60):
        original_limit(key, maximum=1 if key.startswith('research:guest:') else maximum, seconds=seconds)

    async def runner(**kwargs):
        await kwargs['websocket'].send_json({'type':'report','output':'# Available guest findings'})
        await asyncio.Event().wait()

    monkeypatch.setattr(service, 'limit', allow_one_run)
    monkeypatch.setattr(orbit_runner, 'run_private_agent', runner)
    origin = str(http.base_url).rstrip('/')
    socket_url = 'ws://' + urlsplit(origin).netloc + '/ws/orbit'
    http.get('/')

    def start(ws):
        ws.send_json({'task':'What is a bounded question?', 'mode':'quick', 'request_id':str(uuid.uuid4())})

    with http.websocket_connect(socket_url, headers={'Origin':origin}) as first:
        start(first)
        assert first.receive_json()['type']=='started'
        while first.receive_json()['type']!='report':
            pass
        with http.websocket_connect(socket_url, headers={'Origin':origin}) as parallel:
            start(parallel)
            assert parallel.receive_json()['error']['code']=='research_busy'
        first.send_text('cancel')
        while (event := first.receive_json())['type']!='done':
            pass
    assert event['record']['status']=='cancelled'
    assert event['record']['answer']=='# Available guest findings'
    with http.websocket_connect(socket_url, headers={'Origin':origin}) as another:
        start(another)
        assert another.receive_json()['error']['code']=='request_rate_limited'


def test_private_runner_uses_private_cwd_docs_and_strips_account_credentials(secured,monkeypatch):
    from backend.server import orbit_runner
    from backend.server.orbit_auth import UserSession
    from backend.server.orbit_workspace import SNAPSHOT
    from gpt_researcher.utils.enum import Tone
    observed={}
    class Input:
        def write(self,value):observed['job']=json.loads(value)
        async def drain(self):pass
        def close(self):pass
    class Output:
        def __init__(self):self.lines=[json.dumps({'kind':'result','report':'Owned report','urls':[],'images':[],'sources':[]}).encode()+b'\n',b'']
        async def readline(self):return self.lines.pop(0)
    class Process:
        returncode=0;stdin=Input();stdout=Output()
        async def wait(self):return 0
    async def spawn(*args,**kwargs):observed.update(kwargs);return Process()
    monkeypatch.setattr(orbit_runner.asyncio,'create_subprocess_exec',spawn)
    class Bridge:
        async def send_json(self,event):pass
    async def run():
        identity=UserSession(A,'a@example.edu',secured[3],int(time.time())+3600,{})
        reset=CURRENT_USER.set(identity);snapshot=SNAPSHOT.set(None)
        try:
            report,_=await orbit_runner.run_private_agent(websocket=Bridge(),tone=Tone.Objective,report_source='web',task='Question')
            assert report=='Owned report'
        finally:SNAPSHOT.reset(snapshot);CURRENT_USER.reset(reset)
    asyncio.run(run())
    assert A in observed['cwd'] and A in observed['env']['DOC_PATH']
    assert 'SUPABASE_SERVICE_ROLE_KEY' not in observed['env']
    assert 'ORBIT_COOKIE_SECRET' not in observed['env']


def test_same_legacy_id_chat_cancel_is_owner_scoped(secured,monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    import threading
    from backend.server import orbit
    http=secured[0];started=threading.Event();release=threading.Event()
    secured[5][B]['a']={'id':'a','answer':'B separately imported report','status':'complete'}
    class Agent:
        def __init__(self,**kwargs):pass
        async def chat(self,*args):
            started.set()
            while not release.is_set():await asyncio.sleep(.01)
            return 'A answer',{}
    monkeypatch.setattr(orbit,'ChatAgentWithMemory',Agent)
    headers={'Origin':'http://127.0.0.1:8001','X-Orbit-CSRF':'csrf-fixture'}
    with http,ThreadPoolExecutor() as pool:
        future=pool.submit(http.post,'/api/nexus/reports/a/chat',json={'message':'Summarize'},headers={**headers,'Cookie':'orbit_access='+secured[3]+'; orbit_csrf=csrf-fixture'})
        try:
            assert started.wait(3)
            cancel=http.post('/api/nexus/reports/a/chat/cancel',headers={**headers,'Cookie':'orbit_access='+secured[4]+'; orbit_csrf=csrf-fixture'})
            assert cancel.status_code==200
        finally:release.set()
        assert future.result(timeout=5).status_code==200
    assert secured[5][A]['a']['chatMessages'][-1]['content']=='A answer'
    assert 'chatMessages' not in secured[5][B]['a']


def test_archive_dry_run_backs_up_without_cloud_calls(tmp_path,monkeypatch,capsys):
    from scripts import import_orbit_archive as migration
    from types import SimpleNamespace
    source=tmp_path/'legacy.json';original=json.dumps({'old':{'id':'old','answer':'Original report','chatMessages':[{'role':'user','content':'Old question'}]}})
    source.write_text(original);monkeypatch.setattr(migration,'ROOT',tmp_path)
    def forbidden():raise AssertionError('dry-run must not initialize cloud configuration')
    monkeypatch.setattr(migration,'Settings',forbidden)
    asyncio.run(migration.migrate(SimpleNamespace(source=str(source),destination_user=A,preferences_json=None,dry_run=True)))
    backups=list((tmp_path/'.migration/private-imports').glob('*/reports.json'))
    assert len(backups)==1 and backups[0].read_text()==original and source.read_text()==original
    manifest=json.loads(backups[0].with_name('validation.json').read_text())
    assert manifest['dry_run'] and manifest['reports']==1 and not manifest['imported']


def test_archive_malformed_source_fails_before_backup(tmp_path,monkeypatch):
    from scripts import import_orbit_archive as migration
    from types import SimpleNamespace
    source=tmp_path/'legacy.json';source.write_text('[]');monkeypatch.setattr(migration,'ROOT',tmp_path)
    with pytest.raises(ValueError):asyncio.run(migration.migrate(SimpleNamespace(source=str(source),destination_user=A,preferences_json=None,dry_run=True)))
    assert not (tmp_path/'.migration').exists()


@pytest.mark.parametrize('confirmed',[True,False])
def test_archive_import_checks_verified_destination_and_retries_safely(tmp_path,monkeypatch,capsys,confirmed):
    from scripts import import_orbit_archive as migration
    from types import SimpleNamespace
    source=tmp_path/'legacy.json';record={'id':'old','answer':'Preserved text','timestamp':1234567890,'chatMessages':[{'role':'assistant','content':'Preserved chat'}]}
    source.write_text(json.dumps({'old':record}));monkeypatch.setattr(migration,'ROOT',tmp_path)
    settings=SimpleNamespace(service_key='fixture-only',require=lambda:None);saved={};writes=[]
    async def request(method,path,**kwargs):
        assert kwargs.get('service')
        if path.startswith('/auth/v1/admin/users/'):
            return {'id':A,'email_confirmed_at':'2026-01-01' if confirmed else None}
        if path=='/rest/v1/research_reports':return [{'payload':saved['record']}] if saved else []
        if path=='/rest/v1/rpc/orbit_save_report':
            assert kwargs['body']['p_owner']==A
            saved['record']=kwargs['body']['p_record'];writes.append(path);return 'id'
        raise AssertionError(path)
    monkeypatch.setattr(migration,'Settings',lambda:settings)
    monkeypatch.setattr(migration,'AuthService',lambda config:SimpleNamespace(remote=SimpleNamespace(request=request)))
    args=SimpleNamespace(source=str(source),destination_user=A,preferences_json=None,dry_run=False)
    if not confirmed:
        with pytest.raises(ValueError):asyncio.run(migration.migrate(args))
        assert not writes
    else:
        asyncio.run(migration.migrate(args));asyncio.run(migration.migrate(args))
        assert len(writes)==1
        assert all(saved['record'][field]==record[field] for field in ('answer','timestamp','chatMessages'))
        saved['record']['chatMessages'].append({'role':'user','content':'New cloud edit'})
        with pytest.raises(SystemExit):asyncio.run(migration.migrate(args))
        assert len(writes)==1

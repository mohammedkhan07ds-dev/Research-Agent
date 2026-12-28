"""TZ Orbit BFF authentication. Tokens stay in HttpOnly cookies, never browser storage."""
from __future__ import annotations
import asyncio, base64, hashlib, hmac, json, os, re, secrets, time, uuid
from collections import deque
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlencode, urlsplit
import httpx, jwt
from fastapi import APIRouter, HTTPException, Request
from starlette.requests import HTTPConnection
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.exceptions import RequestValidationError
import logging
import socket
from pydantic import BaseModel, ConfigDict, Field, field_validator
from starlette.formparsers import MultiPartException
from backend.server.orbit_guest import CURRENT_GUEST, GuestSession, GUEST_TTL

CURRENT_USER = ContextVar('orbit_user', default=None)
GUEST_API = re.compile(r'/api/orbit/(?:config|research-ready|documents(?:/[^/]+)?|reports(?:/[^/]+(?:/export/(?:pdf|docx|md)|/chat(?:/(?:stream|cancel))?|/followups(?:/[^/]+)?)?)?)')
MAX_HTTP_BODY = 10 * 1024 * 1024 + 64 * 1024

@dataclass
class UserSession:
    id: str
    email: str
    token: str
    expires_at: int
    claims: dict
    created_at: str | None = None

class AuthFailure(Exception):
    def __init__(self, status=401, code='authentication_required', message='Sign in to access your private workspace.'):
        self.status, self.code, self.message = status, code, message

class Settings:
    def __init__(self):
        self.mode=os.getenv('ORBIT_AUTH_MODE','supabase').lower()
        self.guests=os.getenv('ORBIT_ALLOW_GUESTS','false').lower() == 'true'
        self.environment=os.getenv('APP_ENV','development')
        self.app_url=os.getenv('APP_URL','http://127.0.0.1:8002').rstrip('/')
        self.url=os.getenv('SUPABASE_URL','').rstrip('/')
        self.key=os.getenv('SUPABASE_PUBLISHABLE_KEY') or os.getenv('SUPABASE_ANON_KEY','')
        self.service_key=os.getenv('SUPABASE_SERVICE_ROLE_KEY','')
        self.secret=os.getenv('ORBIT_COOKIE_SECRET','')
        self.secure=urlsplit(self.app_url).scheme=='https'
        if not self.secret and self.environment=='development' and urlsplit(self.app_url).hostname in ('127.0.0.1','localhost','::1'):
            # Local-only generated signing material, never written into .env or returned to clients.
            path=Path(__file__).resolve().parents[2]/'data/orbit-cookie-secret'
            try:
                path.parent.mkdir(parents=True,exist_ok=True)
                try:
                    descriptor=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
                    with os.fdopen(descriptor,'w') as stream:stream.write(secrets.token_urlsafe(48))
                except FileExistsError:pass
                self.secret=path.read_text().strip()
            except OSError:pass
    @property
    def local(self):
        return self.mode=='local' and self.environment=='development' and urlsplit(self.app_url).hostname in ('127.0.0.1','localhost','::1')
    @property
    def missing(self):
        missing=[]
        if not self.url: missing.append('SUPABASE_URL')
        if not self.key: missing.append('SUPABASE_PUBLISHABLE_KEY')
        if len(self.secret)<32: missing.append('ORBIT_COOKIE_SECRET (32+ characters)')
        return missing
    def require(self):
        if self.mode=='local' and not self.local: raise AuthFailure(503,'unsafe_local_mode','Local mode is only available on a development loopback origin.')
        if self.local:return
        if self.mode!='supabase' or self.missing: raise AuthFailure(503,'auth_not_configured','Authentication is not configured. Ask the administrator to follow docs/setup/SUPABASE_SETUP.md.')
        self.require_origin()
        remote=urlsplit(self.url)
        if remote.scheme!='https' or not remote.hostname or remote.username or remote.password or remote.path or remote.query or remote.fragment:
            raise AuthFailure(503,'invalid_auth_configuration','The Supabase project URL must be a public HTTPS origin.')
        if self.key.startswith('sb_secret_'): raise AuthFailure(503,'invalid_publishable_key','Use the public publishable/anon key for ordinary authenticated requests.')
        if self.key.count('.')==2:
            try:
                if jwt.decode(self.key,options={'verify_signature':False}).get('role')!='anon': raise ValueError()
            except Exception:raise AuthFailure(503,'invalid_publishable_key','The configured browser/API key must be an anon or publishable key.') from None
    def require_origin(self):
        app = urlsplit(self.app_url)
        if not re.fullmatch(r'https?://(?:[a-zA-Z0-9.-]+|\[[0-9a-fA-F:]+\])(?::[0-9]{1,5})?', self.app_url) or not app.hostname:
            raise AuthFailure(503,'invalid_auth_configuration','APP_URL must be the application origin.')
        if not self.secure and (self.environment!='development' or app.hostname not in ('127.0.0.1','localhost','::1')):
            raise AuthFailure(503,'https_required','HTTPS is required outside loopback development.')
    def require_guests(self):
        if not self.guests or self.mode != 'supabase':
            raise AuthFailure()
        self.require_origin()
        if len(self.secret) < 32:
            raise AuthFailure(503, 'guest_setup_required', 'Guest sessions require a server cookie secret.')
    def cookie(self,name):return ('__Host-orbit-' if self.secure else 'orbit_')+name

class Supabase:
    def __init__(self,settings): self.settings=settings
    async def request(self, method, path, token=None, body=None, params=None, raw=None, mime=None, service=False):
        self.settings.require()
        key=self.settings.service_key if service else self.settings.key
        if not key: raise AuthFailure(503,'server_audit_not_configured','Server-side usage auditing is not configured. See docs/setup/SUPABASE_SETUP.md.')
        headers={'apikey':key,'Accept':'application/json'}
        if token:headers['Authorization']='Bearer '+token
        elif service and key.count('.')==2:headers['Authorization']='Bearer '+key
        if mime:headers['Content-Type']=mime
        if raw is not None and method=='POST':headers['x-upsert']='true'
        if method in ('POST','PATCH'):headers['Prefer']='resolution=merge-duplicates,return=representation'
        try:
            async with httpx.AsyncClient(timeout=20,follow_redirects=False) as client:
                response=await client.request(method,self.settings.url+path,headers=headers,json=body if raw is None else None,content=raw,params=params)
        except (httpx.HTTPError, ValueError) as exc:
            cause = exc.__cause__ or exc.__context__
            for _ in range(5):
                if isinstance(cause, socket.gaierror):
                    raise AuthFailure(
                        503, 'supabase_dns_unavailable',
                        'The Supabase project address could not be resolved. Check the Project URL and project status in the Supabase Dashboard.',
                    ) from None
                if cause is None:
                    break
                cause = cause.__cause__ or cause.__context__
            raise AuthFailure(503,'supabase_unavailable','The account service is temporarily unavailable. Please retry.') from None
        if response.status_code>=400:
            try:code=response.json().get('error_code') or response.json().get('code')
            except Exception:code=None
            if path.startswith('/rest/v1/') and code in ('PGRST202','PGRST205','42P01','42883'):
                raise AuthFailure(503,'migration_required','The workspace schema is not compatible with this application. Ask the administrator to verify the applied migrations and refresh the Supabase API schema cache.')
            if response.status_code==429:raise AuthFailure(429,'auth_rate_limited','Too many requests. Please wait before trying again.')
            if code=='email_not_confirmed':raise AuthFailure(403,'email_unverified','Verify your email before signing in. Check your inbox and spam folder.')
            if path.startswith('/auth/') and response.status_code in (400,401,403,422):raise AuthFailure(401,'invalid_credentials','Sign-in or verification failed. Check your details or request a new link.')
            if response.status_code in (401,403):raise AuthFailure(401,'session_expired','Your session has expired. Sign in again to continue.')
            if response.status_code==404:raise AuthFailure(404,'resource_not_found','This private resource was not found.')
            raise AuthFailure(503,'workspace_unavailable','The private workspace could not be updated. Check Supabase migrations and storage configuration, then retry.')
        if raw is not None or path.startswith('/storage/v1/object/authenticated/'):return response.content
        if not response.content:return None
        try:return response.json()
        except ValueError:raise AuthFailure(503,'invalid_service_response','The account service returned an unreadable response. Please retry.') from None

class AuthService:
    def __init__(self, settings=None):
        self.settings=settings or Settings();self.remote=Supabase(self.settings);self.jwks=None;self.jwks_at=0;self.jwk_lock=asyncio.Lock();self.attempts={};self.refresh_locks={};self.refresh_cache={}
    def limit(self,key,maximum=30,seconds=60):
        now=time.monotonic()
        if key not in self.attempts and len(self.attempts)>=10000:
            self.attempts={item:(window,queue) for item,(window,queue) in self.attempts.items() if queue[-1]>now-window}
            if len(self.attempts)>=10000:
                raise AuthFailure(429,'request_rate_limited','Too many requests. Wait a moment and try again.')
        _,queue=self.attempts.setdefault(key,(seconds,deque()))
        while queue and queue[0]<now-seconds:queue.popleft()
        if len(queue)>=maximum:raise AuthFailure(429,'request_rate_limited','Too many requests. Wait a moment and try again.')
        queue.append(now)
    async def verify(self,token):
        self.settings.require()
        if not token or len(token)>16000:raise AuthFailure()
        try:
            header=jwt.get_unverified_header(token);algorithm=header.get('alg')
            issuer=self.settings.url+'/auth/v1'
            if algorithm in ('ES256','RS256'):
                async with self.jwk_lock:
                    if not self.jwks or time.monotonic()-self.jwks_at>300 or not any(k.get('kid')==header.get('kid') for k in self.jwks.get('keys',[])):
                        self.jwks=await self.remote.request('GET','/auth/v1/.well-known/jwks.json');self.jwks_at=time.monotonic()
                key=next(k for k in self.jwks['keys'] if k.get('kid')==header.get('kid') and k.get('kty') in ('EC','RSA'))
                claims=jwt.decode(token,jwt.PyJWK.from_dict(key).key,algorithms=[algorithm],issuer=issuer,audience='authenticated',options={'require':['exp','iat','sub','iss','aud']})
            elif algorithm=='HS256':
                # Legacy projects: Supabase Auth verifies the signature, not an unverified local claim.
                await self.remote.request('GET','/auth/v1/user',token=token)
                claims=jwt.decode(token,options={'verify_signature':False,'verify_exp':True,'verify_iat':True,'verify_iss':True,'verify_aud':True,'require':['exp','iat','sub','iss','aud']},issuer=issuer,audience='authenticated')
            else:raise ValueError()
            user_id=str(uuid.UUID(claims['sub']))
            if claims.get('role')!='authenticated' or claims.get('is_anonymous'):raise ValueError()
        except AuthFailure:raise
        except Exception:raise AuthFailure(401,'invalid_session','Your session is invalid or expired. Sign in again.') from None
        user=await self.remote.request('GET','/auth/v1/user',token=token)
        if user.get('id')!=user_id or not (user.get('email_confirmed_at') or user.get('confirmed_at')):
            raise AuthFailure(403,'email_unverified','Verify your email before opening your private workspace.')
        return UserSession(user_id,user.get('email',''),token,int(claims['exp']),claims,user.get('created_at'))
    def sign(self,value):
        data=base64.urlsafe_b64encode(json.dumps(value,separators=(',',':')).encode()).decode().rstrip('=')
        signature=hmac.new(self.settings.secret.encode(),data.encode(),hashlib.sha256).hexdigest()
        return data+'.'+signature
    def unsign(self,value):
        try:
            if len(value)>3072:raise ValueError()
            data,signature=value.rsplit('.',1)
            if not hmac.compare_digest(signature,hmac.new(self.settings.secret.encode(),data.encode(),hashlib.sha256).hexdigest()):raise ValueError()
            decoded=json.loads(base64.urlsafe_b64decode(data+'='*(-len(data)%4)))
            if decoded['expires']<time.time():raise ValueError()
            return decoded
        except Exception:raise AuthFailure(400,'link_expired','This link is invalid or expired. Request a new link and open it in the same browser.') from None
    def set_cookie(self,response,name,value,max_age=None,http_only=True):
        response.set_cookie(self.settings.cookie(name),value,max_age=max_age,httponly=http_only,secure=self.settings.secure,samesite='lax',path='/')
    def guest(self, request):
        try:
            data = self.unsign(request.cookies.get(self.settings.cookie('guest'), ''))
        except AuthFailure:
            return None
        return GuestSession.from_signed_data(data)
    async def session_response(self,data,remember=False):
        session=await self.verify(data.get('access_token',''))
        response=JSONResponse({'user':{'id':session.id,'email':session.email},'expires_at':session.expires_at})
        self.set_cookie(response,'access',data['access_token'],max(1,session.expires_at-int(time.time())) if remember else None)
        self.set_cookie(response,'refresh',data['refresh_token'],30*86400 if remember else None)
        self.set_cookie(response,'remember','1' if remember else '0',30*86400 if remember else None)
        return response

class Credentials(BaseModel):
    model_config=ConfigDict(extra='forbid')
    email:str=Field(min_length=3,max_length=254)
    password:str=Field(min_length=1,max_length=128)
    remember:bool=False
    full_name:str=Field(default='',max_length=120)
    @field_validator('email')
    @classmethod
    def email_valid(cls,value):
        if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',value):raise ValueError('Enter a valid email address.')
        return value.strip().lower()
class EmailInput(BaseModel):
    model_config=ConfigDict(extra='forbid')
    email:str=Field(min_length=3,max_length=254)
    @field_validator('email')
    @classmethod
    def email_valid(cls,value):return Credentials.email_valid(value)
class PasswordInput(BaseModel):
    model_config=ConfigDict(extra='forbid')
    password:str=Field(min_length=12,max_length=128)
    current_password:str=Field(default='',max_length=128)


def failure_response(exc):return JSONResponse(status_code=exc.status,headers={'Cache-Control':'no-store'},content={'detail':exc.message,'error':{'code':exc.code,'message':exc.message}})

class OrbitBoundary:
    def __init__(self,app,service):
        self.app,self.service=app,service
        self.uploads = 0
    async def __call__(self,scope,receive,send):
        if scope['type'] not in ('http','websocket'):return await self.app(scope,receive,send)
        request=Request(scope) if scope['type']=='http' else HTTPConnection(scope);path=scope.get('path','');settings=self.service.settings;token=None
        guest = issued_guest = None
        upload_reserved = False
        peer = str((scope.get('client') or ('unknown',))[0])
        public=(path.startswith('/auth/') or path.startswith('/api/auth/') or (path.startswith(('/orbit/', '/nexus/')) and (not path.endswith('.html') or path in ('/orbit/auth.html', '/nexus/auth.html'))) or path.startswith('/site/vendor/') or path in ('/api/health','/favicon.ico','/discover'))
        private_auth=path in ('/api/auth/session','/api/auth/password')
        try:
            if path=='/api/health':
                try:settings.require();ready=True
                except AuthFailure:ready=False
                try:settings.require_guests();guest_ready=True
                except AuthFailure:guest_ready=False
                configured = bool(os.getenv('GOOGLE_API_KEY') and os.getenv('TAVILY_API_KEY')) and (guest_ready or ready and (settings.local or bool(settings.service_key)))
                return await JSONResponse({'status':'online' if configured else 'setup_required','configured':configured,'authentication_configured':ready and not settings.local,'local_development':settings.local})(scope,receive,send)
            if settings.local:
                settings.require()
                if scope.get('client',('127.0.0.1',))[0] not in ('127.0.0.1','::1','localhost','testclient'):raise AuthFailure(403,'local_only','Development local mode is restricted to loopback.')
                return await self.app(scope,receive,send)
            if path.startswith('/api/') or scope['type']=='websocket':
                origin=request.headers.get('origin')
                if origin and origin.rstrip('/')!=settings.app_url:raise AuthFailure(403,'origin_rejected','This request origin is not approved.')
                if scope['type']=='websocket' and origin!=settings.app_url:raise AuthFailure(403,'origin_rejected','Open this workspace from its configured address.')
                if scope['type']=='http' and request.method not in ('GET','HEAD','OPTIONS'):
                    cookie=request.cookies.get(settings.cookie('csrf'),'');header=request.headers.get('x-orbit-csrf','')
                    if not cookie or not hmac.compare_digest(cookie,header):raise AuthFailure(403,'csrf_rejected','Refresh the page before submitting this request.')
            access = request.cookies.get(settings.cookie('access'), '')
            guest_route = settings.guests and not scope.get('orbit_legacy_route') and (path in ('/', '/ws/orbit') or GUEST_API.fullmatch(path))
            if guest_route and path == '/' and access:
                try:
                    token = await self.service.verify(access)
                except AuthFailure:
                    # Render the public shell so the browser can attempt session recovery.
                    pass
            if guest_route and not token and (not access or path == '/'):
                settings.require_guests()
                guest = self.service.guest(request)
                if path == '/' and guest is None:
                    self.service.limit('guest-new:' + peer, maximum=120)
                    guest = issued_guest = GuestSession.create()
                if guest is None:
                    raise AuthFailure(401, 'guest_session_expired', 'Open the research homepage to renew your temporary guest session.')
                self.service.limit('guest:' + guest.id, maximum=100)
                if scope['type'] == 'websocket':
                    self.service.limit('guest-ws:' + peer, maximum=60)
            elif not public or private_auth:
                settings.require()
                if token is None:
                    token=await self.service.verify(access)
                if not (path=='/' or path=='/account' or path.startswith(('/api/orbit/', '/api/nexus/', '/api/account/')) or path in ('/ws/orbit','/ws/nexus','/api/auth/session','/api/auth/password')):
                    raise AuthFailure(403,'legacy_endpoint_disabled','Use the authenticated TZ Orbit workspace endpoint.')
                self.service.limit('user:'+token.id,maximum=180)
                scope['orbit_user']=token
            if scope['type']=='http' and path.startswith('/api/auth/') and request.method=='POST':self.service.limit('auth:'+peer,maximum=20)
            if scope['type']=='http' and request.method in ('POST', 'PUT', 'PATCH') and path.startswith('/api/'):
                body_limit = MAX_HTTP_BODY if path in ('/api/orbit/documents', '/api/account/profile/photo') else 64 * 1024
                length = request.headers.get('content-length')
                if length is not None and (not length.isdecimal() or len(length)>10 or int(length)>body_limit):
                    raise AuthFailure(413,'request_too_large','This request exceeds the allowed upload or message size.')
                reader = receive
                size = 0
                body_done = False
                deadline = time.monotonic() + 60
                async def receive():
                    nonlocal size, body_done
                    if body_done:
                        return await reader()
                    try:
                        message = await asyncio.wait_for(reader(), min(30, deadline-time.monotonic()))
                    except TimeoutError:
                        if request.headers.get('content-type','').startswith('multipart/form-data'):
                            raise MultiPartException('Upload timed out. Please retry.') from None
                        raise HTTPException(408,'The request took too long to upload.') from None
                    size += len(message.get('body', b''))
                    body_done = not message.get('more_body', False)
                    if size > body_limit:
                        if request.headers.get('content-type','').startswith('multipart/form-data'):
                            raise MultiPartException('This upload exceeds the allowed size.')
                        raise HTTPException(413,'This request exceeds the allowed message size.')
                    return message
                if path == '/api/orbit/documents' and request.method == 'POST':
                    if self.uploads >= 2:
                        raise AuthFailure(429,'upload_capacity','Upload capacity reached. Try again shortly.')
                    if guest:
                        self.service.limit('guest-upload:' + guest.id, maximum=8, seconds=3600)
                        self.service.limit('guest-upload:global', maximum=40, seconds=3600)
                    self.uploads += 1
                    upload_reserved = True
        except AuthFailure as exc:
            if scope['type']=='websocket':return await send({'type':'websocket.close','code':4401 if exc.status==401 else 4403,'reason':exc.code})
            if path in ('/','/account') and exc.status==401:return await RedirectResponse('/auth/login',status_code=303)(scope,receive,send)
            if path in ('/','/account') and exc.status==503:return await RedirectResponse('/auth/login?setup=required',status_code=303)(scope,receive,send)
            return await failure_response(exc)(scope,receive,send)
        reset=CURRENT_USER.set(token)
        reset_guest=CURRENT_GUEST.set(guest)
        async def safe_send(message):
            if message['type']=='http.response.start':
                headers=list(message.get('headers',[]))
                if issued_guest:
                    cookie = JSONResponse(None)
                    self.service.set_cookie(cookie, 'guest', self.service.sign({'guest': issued_guest.id, 'expires': issued_guest.expires_at}), GUEST_TTL)
                    headers.extend((name,value) for name,value in cookie.raw_headers if name==b'set-cookie')
                ws_policy = ''
                try:
                    settings.require_origin()
                    ws_policy = ' ' + ('wss://' if settings.secure else 'ws://') + urlsplit(settings.app_url).netloc
                except AuthFailure:
                    pass
                policy = f"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' https: data: blob:; connect-src 'self'{ws_policy}; font-src 'self' data:; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'"
                headers.extend([(b'cache-control',b'no-store'),(b'x-content-type-options',b'nosniff'),(b'referrer-policy',b'no-referrer'),(b'x-frame-options',b'DENY'),(b'content-security-policy',policy.encode('ascii'))]);message={**message,'headers':headers}
            await send(message)
        try:await self.app(scope,receive,safe_send)
        finally:
            if upload_reserved:
                self.uploads -= 1
            CURRENT_GUEST.reset(reset_guest)
            CURRENT_USER.reset(reset)


def install_auth(app,root,service=None):
    service=service or AuthService();app.state.orbit_auth=service
    app.add_exception_handler(AuthFailure,lambda request,exc:failure_response(exc))
    async def validation_error(request,exc):
        return failure_response(AuthFailure(422,'invalid_request','Check the required fields and their allowed lengths. Passwords must contain at least 12 characters.'))
    app.add_exception_handler(RequestValidationError,validation_error)
    class CallbackLogFilter(logging.Filter):
        def filter(self,record):
            if isinstance(record.args,tuple) and len(record.args)>=3 and isinstance(record.args[2],str) and record.args[2].startswith('/auth/callback'):
                values=list(record.args);values[2]='/auth/callback?[redacted]';record.args=tuple(values)
            return True
    logging.getLogger('uvicorn.access').addFilter(CallbackLogFilter())
    router=APIRouter()
    @router.get('/auth/{page}')
    async def page(page:str,request:Request):
        if page=='callback':
            try:
                service.settings.require()
                if request.query_params.get('error'):raise AuthFailure(400,'oauth_cancelled','Google sign-in was cancelled. You can try again.')
                flow=service.unsign(request.cookies.get(service.settings.cookie('flow'),''))
                if request.query_params.get('flow')!=flow['state']:raise AuthFailure(400,'link_expired','The authentication link is invalid. Request a new link.')
                code=request.query_params.get('code','')
                if not code or len(code)>2000:raise AuthFailure(400,'link_expired','This verification link is invalid or expired.')
                data=await service.remote.request('POST','/auth/v1/token',params={'grant_type':'pkce'},body={'auth_code':code,'code_verifier':flow['verifier']})
                session_response=await service.session_response(data)
                response=RedirectResponse('/auth/reset' if flow['kind']=='recovery' else '/auth/onboarding',status_code=303)
                for header,value in session_response.raw_headers:
                    if header==b'set-cookie':response.raw_headers.append((header,value))
                if flow['kind']=='recovery':service.set_cookie(response,'recovery',service.sign({'id':data['user']['id'],'expires':time.time()+600}),600)
                response.delete_cookie(service.settings.cookie('flow'),path='/',secure=service.settings.secure,httponly=True,samesite='lax')
                return response
            except AuthFailure as exc:return RedirectResponse('/auth/login?error='+exc.code,status_code=303)
        if page not in ('login','register','verify','forgot','reset','onboarding'):raise HTTPException(404)
        return FileResponse(root/'frontend/orbit/auth.html')
    @router.get('/api/auth/config')
    async def config(request:Request):
        csrf=request.cookies.get(service.settings.cookie('csrf')) or secrets.token_urlsafe(32)
        try:service.settings.require();configured=True
        except AuthFailure:configured=False
        try:service.settings.require_guests();guest_enabled=True
        except AuthFailure:guest_enabled=False
        guest = service.guest(request) if guest_enabled else None
        response=JSONResponse({'configured':configured,'local_mode':service.settings.local,'guest_enabled':guest_enabled,'guest_reports':bool(guest and (guest.directory/'reports.json').is_file()),'app_origin':service.settings.app_url,'has_access_cookie':bool(request.cookies.get(service.settings.cookie('access'))),'can_resume':bool(request.cookies.get(service.settings.cookie('refresh'))),'csrf':csrf,'setup_guide':'docs/setup/SUPABASE_SETUP.md'})
        service.set_cookie(response,'csrf',csrf,http_only=False)
        return response
    @router.post('/api/auth/login')
    async def login(body:Credentials):
        data=await service.remote.request('POST','/auth/v1/token',params={'grant_type':'password'},body={'email':body.email,'password':body.password})
        return await service.session_response(data,body.remember)
    def flow(kind):
        verifier=secrets.token_urlsafe(48);state=secrets.token_urlsafe(24)
        value={'verifier':verifier,'state':state,'kind':kind,'expires':time.time()+3600}
        challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('=')
        return value,challenge,service.settings.app_url+'/auth/callback?'+urlencode({'flow':state})
    @router.post('/api/auth/register')
    async def register(body:Credentials):
        if len(body.password)<12:raise AuthFailure(422,'weak_password','Use a password of at least 12 characters.')
        value,challenge,redirect=flow('signup')
        data=await service.remote.request('POST','/auth/v1/signup',params={'redirect_to':redirect},body={'email':body.email,'password':body.password,'data':{'full_name':body.full_name.strip()},'code_challenge':challenge,'code_challenge_method':'s256'})
        response=JSONResponse({'message':'Check your email for a verification link. If you already have an account, sign in or recover your password.'})
        service.set_cookie(response,'flow',service.sign(value),3600)
        return response
    @router.post('/api/auth/recover')
    async def recover(body:EmailInput):
        value,challenge,redirect=flow('recovery')
        try:await service.remote.request('POST','/auth/v1/recover',params={'redirect_to':redirect},body={'email':body.email,'code_challenge':challenge,'code_challenge_method':'s256'})
        except AuthFailure as exc:
            if exc.status>=500 or exc.status==429:raise
        response=JSONResponse({'message':'If this email is eligible, a recovery link will arrive shortly. Open it in this browser.'})
        service.set_cookie(response,'flow',service.sign(value),3600)
        return response
    @router.post('/api/auth/oauth')
    async def oauth():
        settings = await service.remote.request('GET', '/auth/v1/settings')
        if not isinstance(settings, dict) or not isinstance(settings.get('external'), dict):
            raise AuthFailure(503, 'invalid_service_response', 'The account service did not return its sign-in settings. Please retry.')
        if not settings['external'].get('google'):
            raise AuthFailure(503, 'google_sign_in_disabled', 'Google sign-in is unavailable. Use email sign-in or contact the administrator.')
        value,challenge,redirect=flow('google')
        response=JSONResponse({'url':service.settings.url+'/auth/v1/authorize?'+urlencode({'provider':'google','redirect_to':redirect,'code_challenge':challenge,'code_challenge_method':'s256'})})
        service.set_cookie(response,'flow',service.sign(value),3600)
        return response
    @router.get('/api/auth/session')
    async def session(request:Request):
        user=request.scope['orbit_user'];return {'user':{'id':user.id,'email':user.email,'email_verified':True,'created_at':user.created_at},'expires_at':user.expires_at}
    @router.post('/api/auth/refresh')
    async def refresh(request:Request):
        token=request.cookies.get(service.settings.cookie('refresh'))
        if not token:
            response=failure_response(AuthFailure())
            response.delete_cookie(service.settings.cookie('access'),path='/',secure=service.settings.secure,httponly=True,samesite='lax')
            return response
        digest=hashlib.sha256(token.encode()).hexdigest()
        lock=service.refresh_locks.setdefault(digest,asyncio.Lock())
        async with lock:
            cached=service.refresh_cache.get(digest)
            if cached and cached[0]>time.monotonic():data=cached[1]
            else:
                try:
                    data=await service.remote.request('POST','/auth/v1/token',params={'grant_type':'refresh_token'},body={'refresh_token':token})
                except AuthFailure as exc:
                    if exc.status!=401:raise
                    response=failure_response(exc)
                    for name in ('access','refresh','remember'):
                        response.delete_cookie(service.settings.cookie(name),path='/',secure=service.settings.secure,httponly=True,samesite='lax')
                    return response
                service.refresh_cache[digest]=(time.monotonic()+10,data)
        for key,value in list(service.refresh_cache.items()):
            if value[0]<time.monotonic():
                service.refresh_cache.pop(key,None)
                if not service.refresh_locks.get(key,lock).locked():service.refresh_locks.pop(key,None)
        return await service.session_response(data,request.cookies.get(service.settings.cookie('remember'))=='1')
    @router.post('/api/auth/logout')
    async def logout(request:Request):
        revoked=True;token=request.cookies.get(service.settings.cookie('access'))
        if token:
            try:await service.remote.request('POST','/auth/v1/logout',token=token,params={'scope':'local'})
            except AuthFailure:revoked=False
        response=JSONResponse({'signed_out':True,'remote_revocation_confirmed':revoked})
        for name in ('access','refresh','remember','flow','recovery','guest'):response.delete_cookie(service.settings.cookie(name),path='/',secure=service.settings.secure,httponly=True,samesite='lax')
        return response
    @router.post('/api/auth/password')
    async def password(request:Request,body:PasswordInput):
        user=request.scope['orbit_user'];recovery=False
        try:recovery=service.unsign(request.cookies.get(service.settings.cookie('recovery'),''))['id']==user.id
        except AuthFailure:pass
        if not recovery:
            if not body.current_password:raise AuthFailure(403,'reauthentication_required','Enter your current password to change it.')
            await service.remote.request('POST','/auth/v1/token',params={'grant_type':'password'},body={'email':user.email,'password':body.current_password})
        await service.remote.request('PUT','/auth/v1/user',token=user.token,body={'password':body.password})
        response=JSONResponse({'message':'Password updated. You can continue to your workspace.'});response.delete_cookie(service.settings.cookie('recovery'),path='/',secure=service.settings.secure,httponly=True,samesite='lax');return response
    app.include_router(router)
    app.add_middleware(OrbitBoundary,service=service)
    return service

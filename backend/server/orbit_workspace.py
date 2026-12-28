"""Supabase persistence uses the verified user's JWT; no shared JSON fallback."""
from __future__ import annotations
import asyncio, hashlib, json, mimetypes, os, re, time, uuid
from contextvars import ContextVar
from io import BytesIO
from pathlib import Path
from urllib.parse import quote, unquote
from fastapi import APIRouter, Request
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field, field_validator
from backend.server.orbit_auth import CURRENT_USER, AuthFailure
from backend.server.orbit_guest import CURRENT_GUEST

SNAPSHOT=ContextVar('orbit_document_snapshot',default=None)
ROOT=Path(__file__).resolve().parents[2]


def user():
    value=CURRENT_USER.get()
    if not value:raise AuthFailure()
    return value

def workspace():
    guest = CURRENT_GUEST.get()
    if guest:
        return guest.directory
    return ROOT/'data/orbit-cache'/str(uuid.UUID(user().id))

def workspace_owner():
    guest = CURRENT_GUEST.get()
    identity = CURRENT_USER.get()
    return 'guest:' + guest.id if guest else identity.id if identity else 'local'

def artifact_stem(record):
    identity=CURRENT_USER.get()
    if identity:return identity.id.replace('-','')+'-'+hashlib.sha256(str(record['id']).encode()).hexdigest()[:20]
    return re.sub(r'[^A-Za-z0-9_-]','_',str(record['id']))[:40]

def owned_path(path):
    if not isinstance(path,str) or not path.startswith(user().id+'/') or any(p in ('..','') for p in path.split('/')):raise AuthFailure(404,'resource_not_found','This private file was not found.')
    return quote(path,safe='/')

class WorkspaceLock:
    def __init__(self):self.locks={}
    async def __aenter__(self):
        key=workspace_owner()
        lock,count=self.locks.get(key,(asyncio.Lock(),0))
        self.locks[key]=(lock,count+1)
        try:
            await lock.acquire()
        except asyncio.CancelledError:
            self.discard(key)
            raise
        return lock
    async def __aexit__(self,*args):
        key=workspace_owner()
        self.locks[key][0].release()
        self.discard(key)

    def discard(self,key):
        lock,count=self.locks[key]
        if count==1:
            del self.locks[key]
        else:
            self.locks[key]=(lock,count-1)


class SupabaseReportStore:
    def __init__(self,service):self.service=service
    async def rows(self,table,**params):
        result=await self.service.remote.request('GET','/rest/v1/'+table,token=user().token,params=params)
        if not isinstance(result,list):raise AuthFailure(503,'invalid_workspace_response','The workspace returned unreadable records. Please retry.')
        return result
    async def get_report(self,report_id):
        rows=await self.rows('research_reports',select='payload',owner_id='eq.'+user().id,legacy_id='eq.'+report_id,limit='1')
        return rows[0]['payload'] if rows else None
    async def list_reports(self,report_ids=None):
        rows=await self.rows('research_reports',select='payload',owner_id='eq.'+user().id,order='original_timestamp.desc.nullslast')
        return [r['payload'] for r in rows if report_ids is None or r['payload'].get('id') in report_ids]
    async def upload_artifacts(self,report):
        exports=dict(report.get('exports') or {})
        for kind,value in list(exports.items()):
            if kind not in ('md','pdf','docx'):raise AuthFailure(422,'invalid_export','Unsupported report export.')
            if value.startswith('storage://'):
                parts=value[len('storage://'):].split('/',1)
                if len(parts)!=2 or parts[0]!='orbit-artifacts':raise AuthFailure(404,'resource_not_found','This private export was not found.')
                owned_path(parts[1]);continue
            path=(ROOT/unquote(value.lstrip('/'))).resolve()
            if not path.is_relative_to(ROOT/'outputs') or not path.is_file() or not path.name.startswith(user().id.replace('-','')+'-'):
                exports.pop(kind);continue  # Legacy shared exports must be regenerated, never exposed.
            remote_path=user().id+'/reports/'+hashlib.sha256(str(report['id']).encode()).hexdigest()[:32]+'/'+path.name
            await self.service.remote.request('POST','/storage/v1/object/orbit-artifacts/'+owned_path(remote_path),token=user().token,raw=path.read_bytes(),mime=mimetypes.guess_type(path.name)[0] or 'text/markdown')
            exports[kind]='storage://orbit-artifacts/'+remote_path
        report['exports']=exports
    async def upsert_report(self,report_id,report):
        if report.get('id')!=report_id:raise AuthFailure(422,'invalid_report','The report identifier is invalid.')
        # Commit findings before optional Storage work. Local export paths cannot
        # be reopened through private downloads, so omit them from this recovery
        # checkpoint; exports can be regenerated from the saved answer.
        checkpoint={**report,'exports':{kind:value for kind,value in (report.get('exports') or {}).items()
                                       if isinstance(value,str) and value.startswith('storage://')}}
        for value in checkpoint['exports'].values():
            parts=value[len('storage://'):].split('/',1)
            if len(parts)!=2 or parts[0]!='orbit-artifacts':raise AuthFailure(404,'resource_not_found','This private export was not found.')
            owned_path(parts[1])
        await self.service.remote.request('POST','/rest/v1/rpc/orbit_save_report',token=user().token,body={'p_record':checkpoint})
        await self.upload_artifacts(report)
        if report.get('exports')==checkpoint['exports']:return
        await self.service.remote.request('POST','/rest/v1/rpc/orbit_save_report',token=user().token,body={'p_record':report})
    async def delete_report(self,report_id):
        existing=await self.get_report(report_id)
        if not existing:return False
        await self.service.remote.request('DELETE','/rest/v1/research_reports',token=user().token,params={'owner_id':'eq.'+user().id,'legacy_id':'eq.'+report_id})
        return True
    async def download_export(self,value,kind):
        parts=value[len('storage://'):].split('/',1)
        if len(parts)!=2 or parts[0]!='orbit-artifacts':raise AuthFailure(404,'resource_not_found','The private export was not found.')
        data=await self.service.remote.request('GET','/storage/v1/object/authenticated/orbit-artifacts/'+owned_path(parts[1]),token=user().token)
        return Response(data,media_type={'pdf':'application/pdf','md':'text/markdown','docx':'application/vnd.openxmlformats-officedocument.wordprocessingml.document'}[kind],headers={'Content-Disposition':'attachment; filename="research-report.'+kind+'"','Cache-Control':'no-store'})
    async def documents(self):
        return await self.rows('user_documents',select='id,filename,storage_path,size_bytes,mime_type,sha256',owner_id='eq.'+user().id,order='created_at.desc')
    async def save_document(self,name,data):
        path=user().id+'/documents/'+uuid.uuid4().hex+'/'+name
        mime={'.txt':'text/plain','.md':'text/markdown','.pdf':'application/pdf','.docx':'application/vnd.openxmlformats-officedocument.wordprocessingml.document'}[Path(name).suffix.lower()]
        await self.service.remote.request('POST','/storage/v1/object/orbit-documents/'+owned_path(path),token=user().token,raw=data,mime=mime)
        try:
            await self.service.remote.request('POST','/rest/v1/user_documents',token=user().token,body={'owner_id':user().id,'filename':name,'storage_path':path,'size_bytes':len(data),'mime_type':mime,'sha256':hashlib.sha256(data).hexdigest()})
        except Exception:
            try:await self.service.remote.request('DELETE','/storage/v1/object/orbit-documents',token=user().token,body={'prefixes':[path]})
            except AuthFailure:pass  # Orphan stays private; original failure is returned.
            raise
    async def delete_document(self,name):
        rows=[d for d in await self.documents() if d['filename']==name]
        if not rows:raise AuthFailure(404,'document_not_found','This document was not found.')
        value=rows[0];owned_path(value['storage_path'])
        await self.service.remote.request('DELETE','/storage/v1/object/orbit-documents',token=user().token,body={'prefixes':[value['storage_path']]})
        await self.service.remote.request('DELETE','/rest/v1/user_documents',token=user().token,params={'owner_id':'eq.'+user().id,'id':'eq.'+value['id']})
    async def snapshot(self):
        path=workspace()/'snapshots'/uuid.uuid4().hex;path.mkdir(parents=True)
        for document in await self.documents():
            name=document['filename']
            if Path(name).name!=name or not re.fullmatch(r'[\w .()-]{1,150}',name):raise AuthFailure(503,'invalid_document','A stored document has an unsafe filename.')
            data=await self.service.remote.request('GET','/storage/v1/object/authenticated/orbit-documents/'+owned_path(document['storage_path']),token=user().token)
            if not data or len(data)>10485760 or (document.get('sha256') and hashlib.sha256(data).hexdigest()!=document['sha256']):raise AuthFailure(503,'document_integrity','A stored document could not be validated. Upload it again.')
            (path/name).write_bytes(data)
        SNAPSHOT.set(path);return path
    async def entitlement(self,mode):
        subscriptions=await self.rows('subscriptions',select='plan,status,entitlements',owner_id='eq.'+user().id,limit='1')
        if not subscriptions:raise AuthFailure(503,'subscription_not_initialized','Your account plan is not initialized. Ask the administrator to check the migrations.')
        subscription=subscriptions[0]
        if subscription['status'] not in ('active','trialing'):raise AuthFailure(403,'plan_inactive','This account plan is not active. Contact the administrator.')
        allowed=subscription.get('entitlements',{}).get('allowed_modes')
        if allowed is not None and (not isinstance(allowed,list) or mode not in allowed):raise AuthFailure(403,'mode_not_available','This research mode is not enabled for your account.')
        if not self.service.settings.service_key:raise AuthFailure(503,'usage_not_configured','Research auditing requires the server-only Supabase credential. Ask the administrator to complete setup.')
        return subscription
    async def usage(self,event_key,event_type,metrics,report_id=None):
        # The service key is confined to append-only server-authored operational records.
        # Every ordinary report/profile/storage request above uses the caller's JWT and RLS.
        row={'owner_id':user().id,'event_key':event_key,'event_type':event_type,'metrics':metrics}
        if report_id:
            rows=await self.rows('research_reports',select='id',owner_id='eq.'+user().id,legacy_id='eq.'+report_id,limit='1')
            if rows:row['report_id']=rows[0]['id']
        await self.service.remote.request('POST','/rest/v1/usage_events',service=True,body=row,params={'on_conflict':'owner_id,event_key'})

class ProfileInput(BaseModel):
    model_config=ConfigDict(extra='forbid')
    full_name:str=Field(default='',max_length=120)
    institution:str=Field(default='',max_length=200)
    department:str=Field(default='',max_length=100)
    subject:str=Field(default='',max_length=120)
    designation:str=Field(default='',max_length=80)
    research_interests:str=Field(default='',max_length=2000)
    orcid:str=Field(default='',max_length=19)
    biography:str=Field(default='',max_length=2000)
    onboarding_complete:bool=True
    @field_validator('orcid')
    @classmethod
    def valid_orcid(cls, value):
        if not value:
            return value
        if not re.fullmatch(r'[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[0-9X]', value):
            raise ValueError('Enter an ORCID in the form 0000-0000-0000-0000.')
        digits = value.replace('-', '')
        total = 0
        for digit in digits[:-1]:
            total = (total + int(digit)) * 2
        check = (12 - total % 11) % 11
        if digits[-1] != ('X' if check == 10 else str(check)):
            raise ValueError('The ORCID check digit is invalid.')
        return value
    @field_validator('designation')
    @classmethod
    def valid_designation(cls,value):
        if value not in ('','Professor','Associate Professor','Assistant Professor','Lecturer','Research Scholar','Independent Researcher','Other'):raise ValueError('Choose a supported designation.')
        return value
    @field_validator('department')
    @classmethod
    def valid_department(cls,value):
        from backend.server.orbit import ACADEMIC_CATALOG
        if value and value not in ACADEMIC_CATALOG:raise ValueError('Choose a department from the academic catalog.')
        return value

class PreferencesInput(BaseModel):
    model_config=ConfigDict(extra='forbid')
    settings:dict=Field(default_factory=dict)
    @field_validator('settings')
    @classmethod
    def valid_settings(cls,value):
        allowed={'theme','light','tone','mode','report_source','domains','source_preference','mcp_enabled','mcp_names','mcp_strategy','department','subject'}
        if set(value)-allowed or len(json.dumps(value))>12000:raise ValueError('Unsupported preference settings.')
        if value.get('theme','dark') not in ('dark','light','system'):raise ValueError('Unsupported theme.')
        from backend.server.orbit import ResearchInput
        ResearchInput(task='Validate research preferences',**{k:v for k,v in value.items() if k in ('tone','mode','report_source','domains','mcp_names','mcp_strategy','department','subject')})
        from backend.server.orbit import MODES
        from gpt_researcher.utils.enum import Tone
        if value.get('mode','quick') not in MODES or value.get('tone','Objective') not in Tone.__members__ or value.get('report_source','web') not in ('web','local','hybrid') or value.get('mcp_strategy','fast') not in ('fast','deep'):raise ValueError('Unsupported research preference.')
        return value

def _normalize_photo(data):
    from PIL import Image, ImageOps
    try:
        with Image.open(BytesIO(data), formats=('JPEG', 'PNG', 'WEBP')) as image:
            if image.width * image.height > 12_000_000 or getattr(image, 'is_animated', False):
                raise ValueError('Unsupported image dimensions or animation')
            normalized = ImageOps.exif_transpose(image).convert('RGB')
            normalized.thumbnail((512, 512))
            output = BytesIO()
            normalized.save(output, format='JPEG', quality=86)
            return output.getvalue()
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        raise AuthFailure(422, 'invalid_profile_photo', 'Choose a static JPEG, PNG or WebP image up to 12 megapixels.') from exc


def install_account(app,store):
    router=APIRouter(prefix='/api/account')
    @router.get('/profile')
    async def profile():
        rows=await store.rows('profiles',select='*',id='eq.'+user().id,limit='1');return rows[0] if rows else {'id':user().id}
    @router.put('/profile')
    async def update_profile(body:ProfileInput):
        optional_columns = {'orcid', 'biography'} - body.model_fields_set
        await store.service.remote.request('POST','/rest/v1/profiles',token=user().token,body={'id':user().id,**body.model_dump(exclude=optional_columns)});return {'saved':True}

    @router.get('/profile/photo')
    async def profile_photo():
        path = owned_path(user().id + '/profile.jpg')
        data = await store.service.remote.request('GET', '/storage/v1/object/authenticated/orbit-profile-photos/' + path, token=user().token)
        return Response(data, media_type='image/jpeg', headers={'Cache-Control':'no-store'})

    @router.put('/profile/photo')
    async def upload_profile_photo(request: Request):
        data = bytearray()
        async for chunk in request.stream():
            if len(data) + len(chunk) > 2_097_152:
                raise AuthFailure(413, 'profile_photo_too_large', 'Choose an image up to 2 MiB.')
            data.extend(chunk)
        encoded = await asyncio.to_thread(_normalize_photo, data)
        path = owned_path(user().id + '/profile.jpg')
        await store.service.remote.request('POST', '/storage/v1/object/orbit-profile-photos/' + path, token=user().token, raw=encoded, mime='image/jpeg')
        return {'saved': True}
    @router.get('/preferences')
    async def preferences():
        rows=await store.rows('user_preferences',select='settings',id='eq.'+user().id,limit='1');return rows[0] if rows else {'settings':{}}
    @router.put('/preferences')
    async def update_preferences(body:PreferencesInput):
        await store.service.remote.request('POST','/rest/v1/user_preferences',token=user().token,body={'id':user().id,'settings':body.settings});return {'saved':True}
    @router.get('/usage')
    async def usage():
        events=await store.rows('usage_events',select='event_type,metrics,created_at',owner_id='eq.'+user().id,order='created_at.desc',limit='200')
        documents=await store.documents()
        summary=await store.service.remote.request('POST','/rest/v1/rpc/orbit_usage_summary',token=user().token,body={})
        return {'summary':summary,'events':events,'document_bytes':sum(d['size_bytes'] for d in documents)}
    app.include_router(router)

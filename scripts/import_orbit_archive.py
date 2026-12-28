"""Explicit administrator import. Never runs during startup or assigns data at signup."""
import argparse,asyncio,hashlib,json,os,shutil,time,uuid,sys
from pathlib import Path
from urllib.parse import unquote,quote
from dotenv import load_dotenv
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from backend.server.orbit_auth import Settings,AuthService,AuthFailure

ROOT=Path(__file__).resolve().parents[1]

async def migrate(args):
    destination=str(uuid.UUID(args.destination_user))
    source=Path(args.source).resolve();raw=source.read_bytes();reports=json.loads(raw)
    if not isinstance(reports,dict) or any(not isinstance(v,dict) or not isinstance(v.get('answer',''),str) for v in reports.values()):raise ValueError('The source archive is malformed.')
    preferences=None
    if args.preferences_json:
        from backend.server.orbit_workspace import PreferencesInput
        preferences=PreferencesInput(settings=json.loads(Path(args.preferences_json).read_text(encoding='utf-8'))).settings
    backup=ROOT/'.migration/private-imports'/(time.strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]);backup.mkdir(parents=True,exist_ok=False);shutil.copy2(source,backup/'reports.json')
    manifest={'source_sha256':hashlib.sha256(raw).hexdigest(),'destination_user':destination,'reports':len(reports),'dry_run':args.dry_run,'imported':[],'skipped':[],'failures':[]}
    if args.dry_run:
        manifest['message']='Local validation only. No cloud writes. Destination verification is mandatory for an actual import.'
        (backup/'validation.json').write_text(json.dumps(manifest,indent=2));print(json.dumps({k:v for k,v in manifest.items() if k!='destination_user'},indent=2));return
    settings=Settings();settings.require()
    if not settings.service_key:raise ValueError('SUPABASE_SERVICE_ROLE_KEY is required only for this explicit administrator action and server-owned usage.')
    service=AuthService(settings)
    account=await service.remote.request('GET','/auth/v1/admin/users/'+destination,service=True)
    if account.get('id')!=destination or not (account.get('email_confirmed_at') or account.get('confirmed_at')):raise ValueError('The destination must be a verified Supabase account.')
    if preferences is not None:
        await service.remote.request('POST','/rest/v1/user_preferences',service=True,body={'id':destination,'settings':preferences})
    for legacy_id,value in reports.items():
        try:
            record={**value,'id':str(value.get('id') or legacy_id)}
            current=await service.remote.request('GET','/rest/v1/research_reports',service=True,params={'owner_id':'eq.'+destination,'legacy_id':'eq.'+record['id'],'select':'payload','limit':'1'})
            if current:
                if current[0]['payload'].get('answer')!=record.get('answer','') or current[0]['payload'].get('chatMessages',[])!=record.get('chatMessages',[]):raise ValueError('A destination report has changed; it was not overwritten.')
                manifest['skipped'].append(record['id']);continue
            exports={};legacy_exports=dict(record.get('exports') or {})
            for kind,relative in legacy_exports.items():
                if kind not in ('md','pdf','docx') or not isinstance(relative,str):continue
                path=(ROOT/unquote(relative.lstrip('/'))).resolve()
                if not path.is_relative_to(ROOT/'outputs') or not path.is_file():continue
                remote=destination+'/reports/'+hashlib.sha256(record['id'].encode()).hexdigest()[:32]+'/imported.'+kind
                mime={'md':'text/markdown','pdf':'application/pdf','docx':'application/vnd.openxmlformats-officedocument.wordprocessingml.document'}[kind]
                await service.remote.request('POST','/storage/v1/object/orbit-artifacts/'+quote(remote,safe='/'),service=True,raw=path.read_bytes(),mime=mime)
                exports[kind]='storage://orbit-artifacts/'+remote
            record['exports']=exports;record.pop('pdf_layout_version',None)
            record['import_provenance']={'archive_sha256':manifest['source_sha256'],'legacy_id':legacy_id,'content_sha256':hashlib.sha256(record.get('answer','').encode()).hexdigest()}
            await service.remote.request('POST','/rest/v1/rpc/orbit_save_report',service=True,body={'p_record':record,'p_owner':destination})
            saved=await service.remote.request('GET','/rest/v1/research_reports',service=True,params={'owner_id':'eq.'+destination,'legacy_id':'eq.'+record['id'],'select':'payload','limit':'1'})
            if not saved or saved[0]['payload'].get('answer')!=record.get('answer') or saved[0]['payload'].get('chatMessages',[])!=record.get('chatMessages',[]):raise ValueError('Import verification failed.')
            manifest['imported'].append(record['id'])
        except (AuthFailure,ValueError,OSError) as exc:
            manifest['failures'].append({'id':legacy_id,'error':getattr(exc,'code',type(exc).__name__)})
    (backup/'validation.json').write_text(json.dumps(manifest,indent=2))
    print(json.dumps({'imported':len(manifest['imported']),'skipped':len(manifest['skipped']),'failures':manifest['failures'],'validation_file':str(backup/'validation.json')},indent=2))
    if manifest['failures']:raise SystemExit(1)

if __name__=='__main__':
    load_dotenv(ROOT/'.env')
    parser=argparse.ArgumentParser(description='TZ Orbit administrator archive import')
    parser.add_argument('--source',default=str(ROOT/'data/reports.json'))
    parser.add_argument('--destination-user',required=True,help='Verified Supabase Auth UUID; never inferred from signup')
    parser.add_argument('--preferences-json',help='Optional explicit exported preferences JSON for the verified destination')
    parser.add_argument('--dry-run',action='store_true')
    args=parser.parse_args()
    try:asyncio.run(migrate(args))
    except (AuthFailure,ValueError,OSError,json.JSONDecodeError) as exc:
        print('Import stopped safely: '+getattr(exc,'message',str(exc)));raise SystemExit(1)

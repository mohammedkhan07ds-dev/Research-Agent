"""Auth UI uses explicit HTTP fixtures; workspace geometry uses the source checkpoint."""
import json,os,time,zipfile,hashlib
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1];BASE=os.getenv('ORBIT_TEST_BASE','http://127.0.0.1:8003');OUT=ROOT/'test-results/orbit'
CHECKPOINT=Path(os.getenv('ORBIT_UI_CHECKPOINT',str(ROOT/'.migration/tz-orbit-20261204-170400/source-checkpoint.zip')))

def main():
 OUT.mkdir(parents=True,exist_ok=True);checks=[];errors=[]
 with sync_playwright() as pw:
  browser=pw.chromium.launch(channel='msedge',headless=True)
  page=browser.new_page(viewport={'width':1440,'height':1000},reduced_motion='reduce');page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(BASE);expect(page.locator('.brand-text')).to_have_text('TZ Orbit');expect(page.locator('.hero-title')).to_have_text('Intelligence without limits.');expect(page.locator('.hero-italic')).to_have_text('Discover the unknown.')
  with zipfile.ZipFile(CHECKPOINT) as archive:
   prefix='frontend/orbit/' if 'frontend/orbit/index.html' in archive.namelist() else 'frontend/nexus/'
   assert archive.read(prefix+'styles.css')==(ROOT/'frontend/orbit/styles.css').read_bytes()
   assert archive.read(prefix+'integration.css')==(ROOT/'frontend/orbit/integration.css').read_bytes()
   reference=browser.new_page(viewport={'width':1440,'height':1000},reduced_motion='reduce')
   config=page.request.get(BASE+'/api/orbit/config').json()
   def baseline(route):
    path=urlsplit(route.request.url).path
    if path=='/':path='/orbit/index.html'
    if path.startswith(('/orbit/','/nexus/')):
     entry=prefix+path.split('/',2)[2]
     if entry in archive.namelist():route.fulfill(body=archive.read(entry).replace(b'<body>',b'<body data-orbit-mode="guest">') if prefix=='frontend/orbit/' and entry.endswith('index.html') else archive.read(entry),content_type={'.js':'text/javascript','.css':'text/css','.svg':'image/svg+xml','.html':'text/html'}.get(Path(entry).suffix,'application/octet-stream'));return
    if path.startswith('/site/vendor/'):
     local=ROOT/'frontend'/path.removeprefix('/site/')
     route.fulfill(path=str(local));return
    if path=='/api/auth/config':route.fulfill(json={'configured':True,'guest_enabled':True,'csrf':'baseline-fixture','app_origin':'https://orbit-baseline.test'});return
    if path=='/api/orbit/config':route.fulfill(json=config);return
    if path=='/api/orbit/documents':route.fulfill(json=[]);return
    if path=='/api/health':route.fulfill(json={'status':'online','configured':True});return
    route.fulfill(status=404,body='{}')
   reference.on('pageerror',lambda e:errors.append('baseline: '+str(e)))
   reference.route('https://orbit-baseline.test/**',baseline);reference.goto('https://orbit-baseline.test')
   expect(reference.locator('.hero-title')).to_have_class('hero-title anim-item is-visible')
   expect(page.locator('.hero-title')).to_have_class('hero-title anim-item is-visible')
   selectors=['.hero-title','.hero-italic','#research-form','#planetary-horizon','.top-nav']
   geometries=[]
   for width,height in [(1440,1000),(820,1180),(390,844)]:
    for current in (page,reference):current.set_viewport_size({'width':width,'height':height});expect(current.locator('#department-trigger')).to_be_visible();current.wait_for_timeout(500)
    for selector in selectors:
     before=reference.locator(selector).bounding_box();after=page.locator(selector).bounding_box()

     delta={k:round(after[k]-before[k],2) for k in ['x','y','width','height']};geometries.append({'width':width,'selector':selector,'delta':delta})
    page.screenshot(path=str(OUT/f'preserved-home-{width}.png'))
   reference.close()
  geometry_failures=[item for item in geometries if any(abs(d)>1 for d in item['delta'].values())]
  checks.append('Original styles byte-identical; historical geometry comparison recorded at three widths')
  page.close()

  # No real passwords, users, email or Google requests are sent.
  page=browser.new_page(viewport={'width':1440,'height':1000},reduced_motion='reduce');page.on('pageerror',lambda e:errors.append(str(e)))
  page.route('**/api/auth/config',lambda r:r.fulfill(json={'configured':True,'local_mode':False,'csrf':'browser-fixture'}))
  page.route('**/api/auth/session',lambda r:r.fulfill(json={'user':{'id':'11111111-1111-4111-8111-111111111111','email':'scholar@example.edu'},'expires_at':int(time.time())+3600}))
  page.route('**/api/account/profile',lambda r:r.fulfill(json={'full_name':'Test Scholar','institution':'Example institution'} if r.request.method=='GET' else {'saved':True}))
  page.route('**/api/account/preferences',lambda r:r.fulfill(json={'settings':{}} if r.request.method=='GET' else {'saved':True}))
  page.route('**/api/account/usage',lambda r:r.fulfill(json={'subscription':{'plan':'free','status':'active'},'events':[],'summary':{'research_sessions':0,'successful_reports':0,'failed_sessions':0},'document_bytes':0}))
  for mode in ['login','register','forgot','verify','reset','onboarding']:
   page.goto(BASE+'/auth/'+mode);expect(page.locator('h1')).to_have_text('Your next discovery awaits.')
   for theme in ['dark','light']:
    for width,height in [(1440,1000),(820,1180),(390,844)]:
     page.set_viewport_size({'width':width,'height':height});page.evaluate('(t)=>{if(document.documentElement.dataset.theme!==t)document.getElementById("auth-theme").click()}',theme);page.screenshot(path=str(OUT/f'auth-{mode}-{theme}-{width}.png'),full_page=True)
     assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
  checks.append('All six auth/onboarding pages: dark/light desktop/tablet/mobile without horizontal overflow')
  page.goto(BASE+'/auth/login');page.locator('[name=email]').fill('scholar@example.edu');page.locator('[name=password]').fill('private-test-password')
  page.get_by_role('button',name='Show password').click();expect(page.locator('[name=password]')).to_have_attribute('type','text')
  pending=[]
  page.route('**/api/auth/login',lambda route:pending.append(route))
  page.locator('#auth-submit').click();expect(page.locator('#auth-submit')).to_be_disabled();page.locator('#auth-form').evaluate('(e)=>e.requestSubmit()');assert len(pending)==1
  assert pending[0].request.headers['x-orbit-csrf']=='browser-fixture'
  pending[0].fulfill(status=401,json={'error':{'message':'Invalid credentials. Check your details and retry.'}});expect(page.locator('#auth-error')).to_contain_text('Invalid credentials');expect(page.locator('#auth-submit')).to_be_enabled()
  page.unroute('**/api/auth/login');page.route('**/api/auth/login',lambda route:route.fulfill(json={'user':{'id':'fixture'},'expires_at':int(time.time())+3600}))
  page.locator('#auth-submit').click();page.wait_for_url(BASE+'/')
  expect(page.get_by_label('Your account')).to_be_visible();page.get_by_label('Your account').click();page.get_by_role('button',name='My Profile',exact=True).click();expect(page.locator('#orbit-account-dialog')).to_contain_text('My academic profile');expect(page.locator('#orbit-account-dialog [name=institution]')).to_have_value('Example institution')
  page.locator('#orbit-account-dialog').get_by_role('button',name='Close',exact=True).click()
  page.get_by_label('Your account').click();page.get_by_role('button',name='Research Usage').click();expect(page.locator('#orbit-account-dialog')).to_contain_text('No payments or prices')
  page.locator('#orbit-account-dialog').get_by_role('button',name='Close',exact=True).click()
  checks.append('Login fixture: password visibility, duplicate prevention, CSRF header, error recovery, profile and usage menu')
  page.goto(BASE+'/auth/register');page.locator('[name=full_name]').fill('Test Scholar');page.locator('[name=email]').fill('scholar@example.edu');page.locator('[name=password]').fill('private-test-password');page.locator('[name=confirm_password]').fill('different-password');page.locator('#auth-submit').click();expect(page.locator('#auth-error')).to_contain_text('passwords match')
  page.route('**/api/auth/register',lambda r:r.fulfill(json={'message':'Check email'}));page.locator('[name=confirm_password]').fill('private-test-password');page.locator('#auth-submit').click();page.wait_for_url('**/auth/verify')
  page.goto(BASE+'/auth/forgot');page.route('**/api/auth/recover',lambda r:r.fulfill(json={'message':'If this email is eligible, a recovery link will arrive.'}));page.locator('[name=email]').fill('scholar@example.edu');page.locator('#auth-submit').click();expect(page.locator('#auth-message')).to_contain_text('If this email is eligible')
  page.goto(BASE+'/auth/reset');page.route('**/api/auth/password',lambda r:r.fulfill(json={'message':'Password updated.'}));page.locator('[name=password]').fill('new-private-password');page.locator('[name=confirm_password]').fill('new-private-password');page.locator('#auth-submit').click();expect(page.locator('#auth-message')).to_contain_text('Password updated')
  checks.append('Registration, email-verification page, generic recovery and reset UI use mocked transport')
  assert not errors,errors;page.close();browser.close()
 result={'passed':len(checks),'checks':checks,'errors':errors,'geometry':geometries,'geometry_failures':geometry_failures,'auth_transport':'mocked; no live accounts created'}
 (OUT/'browser-results.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k!='geometry'},indent=2))

 assert not geometry_failures, 'Historical layout differs; see browser-results.json'

if __name__=='__main__':main()

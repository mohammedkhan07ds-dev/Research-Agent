"""Browser acceptance: actual saved report + explicitly mocked transport failures/modes.

Run serially against python run.py. This script never starts live provider research.
"""
import json
import os
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'test-results/orbit-workspace'
BASE=os.getenv('ORBIT_TEST_BASE','http://127.0.0.1:8002').rstrip('/')


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    checks=[]
    errors=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='msedge',headless=True)
        context=browser.new_context(viewport={'width':1440,'height':1000},device_scale_factor=1)
        page=context.new_page()
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.add_init_script("""window.globeFrames=0;window.starFrames=0;const clear=CanvasRenderingContext2D.prototype.clearRect;CanvasRenderingContext2D.prototype.clearRect=function(...args){if(this.canvas.id==='globe-canvas')globeFrames++;if(this.canvas.id==='starfield-canvas')starFrames++;return clear.apply(this,args)};""")
        page.goto(BASE);page.wait_for_timeout(2000)
        page.screenshot(path=str(OUT/'landing-desktop.png'))
        first=page.evaluate('starFrames');page.wait_for_timeout(150);assert page.evaluate('starFrames')>first
        checks.append('Original starfield animates')
        migrated={selector:page.locator(selector).bounding_box() for selector in ['.hero-title','.hero-italic','#research-form','#planetary-horizon']}
        # Serve original frontend files through the browser harness. Parent app is never started or written.
        reference=context.new_page()
        def original(route):
            path=urlsplit(route.request.url).path
            if path=='/':path='/static/index.html'
            if path.startswith('/static/'):
                source=ROOT.parent/'static'/Path(path).name
                if source.exists():
                    route.fulfill(path=str(source),content_type={'html':'text/html','js':'application/javascript','css':'text/css'}[source.suffix[1:]])
                    return
            if path=='/api/health':route.fulfill(json={'status':'online','configured':True});return
            if path=='/api/research':route.fulfill(json={'session_id':'reference-fixture'});return
            if path.endswith('/stream'):route.fulfill(content_type='text/event-stream',body='event: progress\ndata: {"action":"Reference layout fixture","step":1}\n\n');return
            route.fulfill(status=404,body='{}')
        reference.route('https://nexus-reference.test/**',original)
        reference.goto('https://nexus-reference.test');reference.wait_for_timeout(2000)
        reference.screenshot(path=str(OUT/'original-landing-desktop.png'))
        baseline={selector:reference.locator(selector).bounding_box() for selector in migrated}
        geometry={selector:{k:round(migrated[selector][k]-baseline[selector][k],2) for k in ['x','y','width','height']} for selector in migrated}
        assert all(abs(delta)<=1 for differences in geometry.values() for delta in differences.values()),geometry
        checks.append('Hero, input and planet geometry match original within 1 px at 1440x1000')
        reference.locator('#topic-input').fill('Reference animation fixture')
        reference.locator('#research-submit').click();reference.wait_for_timeout(1900)
        reference.screenshot(path=str(OUT/'original-globe.png'))
        reference.close()
        page.locator('#research-submit').click();expect(page.locator('#form-error')).to_contain_text('meaningful')
        checks.append('Topic validation')

        holder={}
        def fake_socket(ws):
            holder['ws']=ws
            def incoming(message):
                if message=='cancel':
                    holder['record']['status']='cancelled'
                    ws.send(json.dumps({'type':'done','record':holder['record']}));return
                request=json.loads(message);holder['request']=request
                holder['record']={'id':'browser-fixture','question':request['task'],'mode':request['mode'],'status':'complete','duration':4,'timestamp':1796334000000,'answer':'# Fixture report\n\n[Source](https://example.org)\n\n| A | B |\n|---|---|\n| one | two |\n\n<script>window.xss=true</script><img src=x onerror="window.xss=true">','sources':{'https://example.org':{'title':'Fixture source','retrieved':True}},'events':[{'type':'logs','content':'subqueries','output':'Fixture research question'}],'figures':[],'chatMessages':[],'exports':{}}
                ws.send(json.dumps({'type':'started','id':'browser-fixture'}))
                ws.send(json.dumps({'type':'logs','content':'subqueries','output':'Fixture planning event','elapsed':1}))
                ws.send(json.dumps({'type':'logs','content':'added_source_url','metadata':'https://example.org','output':'Fixture source discovered','elapsed':2}))
                ws.send(json.dumps({'type':'report','output':holder['record']['answer']}))
            ws.on_message(incoming)
        page.route_web_socket('**/ws/orbit',fake_socket)
        for mode in ['quick','deep','professional']:
            page.locator(f'[data-mode="{mode}"]').click();page.locator('#topic-input').fill('Browser contract fixture '+mode);page.locator('#topic-input').press('Enter')
            expect(page.locator('#research-stage')).to_be_visible();page.wait_for_timeout(900)
            assert holder['request']['mode']==mode
            assert page.locator('#progress-track').get_attribute('aria-valuenow') is None
            if mode=='quick':
                first=page.evaluate('globeFrames');page.wait_for_timeout(200);assert page.evaluate('globeFrames')>first
                page.locator('#live-detail summary').click();page.screenshot(path=str(OUT/'globe-activity.png'))
                checks.append('Rotating globe, indeterminate progress and expandable real-event interface')
            holder['ws'].send(json.dumps({'type':'done','record':holder['record']}))
            expect(page.locator('#completion-card')).to_be_visible(timeout=6000)
            expect(page.locator('#research-submit')).to_be_enabled()
            assert '%' not in page.locator('#completion-summary').inner_text()
            if mode=='quick':
                page.wait_for_timeout(400);page.screenshot(path=str(OUT/'completion.png'))
                first=page.evaluate('globeFrames');page.wait_for_timeout(150);assert page.evaluate('globeFrames')==first
                page.locator('#view-report-btn').click();expect(page.locator('#report-markdown table')).to_be_visible()
                assert not page.evaluate('window.xss || false')
                checks.append('Completion animation stops globe; Markdown table and XSS sanitization')
                page.locator('#sidebar-new').click()
            else:page.locator('#new-research-btn').click()
            page.wait_for_timeout(700)
        checks.append('Quick, Deep and Professional browser payload mappings')
        page.locator('#nav-settings').click();expect(page.locator('#setting-mode')).to_be_visible();page.locator('#setting-mode').select_option('multi_agent');page.locator('#dialog-close').click()
        page.locator('#topic-input').fill('Multi-agent contract fixture');page.locator('#research-submit').click();page.wait_for_timeout(900)
        assert holder['request']['mode']=='multi_agent'
        page.locator('#cancel-research').click();expect(page.locator('#completion-card')).to_be_visible(timeout=6000);expect(page.locator('#completion-status')).to_contain_text('CANCELLED')
        page.locator('#new-research-btn').click();page.wait_for_timeout(700)
        checks.append('Multi-Agent browser mapping and Stop Research terminal state')
        page.locator('[data-mode="quick"]').click();page.locator('#topic-input').fill('Disconnected websocket fixture');page.locator('#research-submit').click();page.wait_for_timeout(800)
        holder['ws'].close();expect(page.locator('#completion-card')).to_be_visible(timeout=6000);expect(page.locator('#completion-error-detail')).to_contain_text('connection closed');expect(page.locator('#research-submit')).to_be_enabled()
        checks.append('Disconnected WebSocket exits loading and exposes recovery')
        page.locator('#new-research-btn').click();page.wait_for_timeout(700)
        page.locator('#topic-input').fill('Provider failure fixture');page.locator('#research-submit').click();page.wait_for_timeout(800)
        holder['ws'].send(json.dumps({'type':'error','output':'Provider quota reached (test fixture)'}));expect(page.locator('#completion-card')).to_be_visible(timeout=6000);expect(page.locator('#completion-error-detail')).to_contain_text('Provider quota');page.screenshot(path=str(OUT/'failure.png'))
        page.locator('#new-research-btn').click();page.wait_for_timeout(700)
        checks.append('Provider failure exits loading and shows backend error')

        # Actual stored report, surviving the server restart. No mocked archive/chat data here.
        live=json.loads((OUT/'live-result.json').read_text())
        page.locator('#nav-intelligence').click();expect(page.locator('.archive-row')).to_have_count(1)
        page.get_by_label('Search saved reports').fill('no-such-report');expect(page.locator('.archive-row')).to_have_count(0)
        page.get_by_label('Search saved reports').fill('NASA');expect(page.locator('.archive-row')).to_have_count(1)
        page.get_by_label('Filter by research mode').select_option('deep');expect(page.locator('.archive-row')).to_have_count(0)
        page.get_by_label('Filter by research mode').select_option('quick');page.screenshot(path=str(OUT/'archive.png'))
        page.get_by_role('button',name='Open report',exact=True).click();expect(page.locator('#report-markdown h1')).to_be_visible()
        checks.append('Actual report survives restart; archive search/filter/reopen')
        page.wait_for_timeout(300);page.screenshot(path=str(OUT/'report-dark.png'))
        page.locator('#toggle-reader').click();page.screenshot(path=str(OUT/'report-light.png'))
        link=page.locator('#report-markdown a[href^="http"]').first;link.hover();expect(page.locator('#citation-preview')).to_be_visible();page.screenshot(path=str(OUT/'citation-preview.png'));link.click();expect(page.locator('.source-card.highlighted')).to_be_visible()
        checks.append('Citation hover preview and source navigation')
        page.locator('[data-side="figures"]').click();assert page.locator('#side-figures details').count()>0
        page.locator('#side-figures details').first.locator('summary').click();page.screenshot(path=str(OUT/'figures.png'))
        checks.append('Actual extracted source figures displayed')
        page.locator('[data-side="chat"]').click();expect(page.locator('.chat-message.assistant')).to_have_count(1)
        page.get_by_role('button',name='Add to report',exact=True).click();expect(page.locator('#followup-controls')).to_be_visible();page.screenshot(path=str(OUT/'assistant-followup.png'))
        for kind in ['md','docx','pdf']:
            page.locator('#export-menu').evaluate('(e)=>e.open=true')
            with page.expect_download(timeout=90000) as info:
                page.locator('#download-report-btn' if kind=='md' else f'#export-menu [data-export="{kind}"]').click()
            info.value.save_as(str(OUT/('followup-export.'+kind)))
        assert '## Follow-up:' in (OUT/'followup-export.md').read_text(encoding='utf-8')
        from docx import Document
        assert 'Follow-up:' in '\n'.join(p.text for p in Document(OUT/'followup-export.docx').paragraphs)
        from pypdf import PdfReader
        assert 'Follow-up:' in '\n'.join(p.extract_text() for p in PdfReader(OUT/'followup-export.pdf').pages)
        page.get_by_role('button',name='Remove from report',exact=True).click();expect(page.locator('#followup-controls')).to_have_count(0)
        original=page.request.get(BASE+'/api/orbit/reports/'+live['id']).json();assert original['answer']==original['original_report']
        checks.append('Actual assistant add/remove; current follow-up included in Markdown, Word and PDF downloads; original restored')
        page.locator('#nav-settings').click();expect(page.locator('#document-upload')).to_be_visible();page.screenshot(path=str(OUT/'settings.png'))
        page.locator('#document-upload').set_input_files({'name':'nexus-browser-fixture.txt','mimeType':'text/plain','buffer':b'Browser document upload verification. No live research uses this file.'})
        expect(page.locator('#document-list')).to_contain_text('nexus-browser-fixture.txt')
        page.once('dialog',lambda d:d.accept());page.locator('.document-row').filter(has_text='nexus-browser-fixture.txt').get_by_role('button',name='Remove').click();expect(page.locator('#document-list')).not_to_contain_text('nexus-browser-fixture.txt')
        page.locator('#dialog-close').click();checks.append('Document upload/list/confirmed removal')
        page.locator('#sidebar-new').click();page.wait_for_timeout(1300)
        page.set_viewport_size({'width':390,'height':844});page.wait_for_timeout(500);page.screenshot(path=str(OUT/'landing-mobile.png'))
        assert page.evaluate('document.documentElement.scrollWidth')==390
        expect(page.locator('#nav-settings')).to_be_visible();expect(page.locator('#nav-intelligence')).to_be_visible()
        page.locator('#nav-intelligence').click();page.get_by_role('button',name='Open report',exact=True).click();expect(page.locator('#utility-dialog')).not_to_be_visible();expect(page.locator('#report-screen')).to_be_visible();page.wait_for_timeout(300);expect(page.locator('#workspace-sidebar')).not_to_be_visible();expect(page.locator('#assistant-panel')).not_to_be_visible()
        page.screenshot(path=str(OUT/'report-mobile.png'))
        assert page.evaluate('document.documentElement.scrollWidth')==390
        page.locator('#toggle-assistant').click();expect(page.locator('#assistant-panel')).to_be_visible();page.screenshot(path=str(OUT/'assistant-mobile.png'))
        page.locator('#close-assistant').click();expect(page.locator('#assistant-panel')).not_to_be_visible()
        checks.append('390px mobile navigation, landing/report no horizontal overflow, collapsible panels')
        page.locator('#nav-docs').click();expect(page.locator('#dialog-title')).to_have_text('NEXUS Documentation');page.screenshot(path=str(OUT/'documentation.png'));page.locator('#dialog-close').click()
        checks.append('Documentation and attribution accessible')
        assert not errors,errors
        checks.append('No browser JavaScript errors')
        browser.close()
    result={'checks':checks,'passed':len(checks),'errors':errors,'original_geometry_deltas':geometry}
    (OUT/'browser-results.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()

"""Deterministic browser acceptance; mocked research transport consumes no API quota."""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

BASE = os.getenv('ORBIT_TEST_BASE','http://127.0.0.1:8002')
OUT = Path('test-results/refinement')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    checks, errors = [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='msedge', headless=True)
        page = browser.new_page(viewport={'width':1440,'height':1000}, reduced_motion='reduce')
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(BASE)
        page.locator('#department-trigger').click()
        search=page.get_by_role('combobox',name='Search departments')
        search.fill('Electrical')
        page.get_by_role('option',name='Electrical Engineering',exact=False).click()
        expect(page.locator('#department-trigger')).to_contain_text('EE')
        page.locator('#subject-trigger').click()
        page.get_by_role('combobox',name='Search or enter a custom subject').fill('Power grid resilience')
        page.get_by_role('option',name='Use custom subject: Power grid resilience').click()
        expect(page.locator('#academic-subject')).to_have_value('Power grid resilience')
        # Reset dependent fields, custom departments and keyboard selection.
        page.locator('#department-trigger').click()
        page.get_by_role('combobox',name='Search departments').fill('General Research')
        page.get_by_role('option',name='General Research',exact=False).click()
        expect(page.locator('#academic-subject')).to_have_value('')
        expect(page.locator('#academic-department')).to_have_value('')
        page.locator('#department-trigger').click()
        page.get_by_role('combobox',name='Search departments').fill('no-such-department')
        expect(page.locator('.academic-empty')).to_contain_text('No matching')
        page.keyboard.press('Escape')
        expect(page.locator('#department-trigger')).to_be_focused()
        page.locator('#department-trigger').click()
        page.get_by_role('combobox',name='Search departments').fill('Custom Department')
        page.get_by_role('option',name='Custom Department',exact=False).click()
        page.get_by_role('combobox',name='Custom department name').fill('Urban Informatics')
        page.get_by_role('option',name='Use Urban Informatics').click()
        expect(page.locator('#academic-custom-department')).to_have_value('Urban Informatics')
        page.locator('#department-trigger').click()
        page.get_by_role('combobox',name='Search departments').fill('CSE')
        page.keyboard.press('ArrowDown');page.keyboard.press('Enter')
        expect(page.locator('#academic-department')).to_have_value('Computer Science and Engineering')
        page.locator('#subject-trigger').click()
        page.get_by_role('combobox',name='Search or enter a custom subject').fill('Algorithms')
        page.keyboard.press('ArrowDown');page.keyboard.press('ArrowDown');page.keyboard.press('Enter')
        expect(page.locator('#academic-subject')).to_have_value('Algorithms')
        for theme in ['dark','light']:
            for width,height in [(1440,1000),(820,1180),(390,844)]:
                page.set_viewport_size({'width':width,'height':height})
                page.evaluate('(t)=>document.documentElement.dataset.theme=t',theme)
                page.locator('#department-trigger').click()
                box=page.locator('#academic-popover').bounding_box()
                assert box['x']>=0 and box['y']>=0 and box['x']+box['width']<=width and box['y']+box['height']<=height
                page.screenshot(path=str(OUT/f'dropdown-{theme}-{width}.png'))
                page.keyboard.press('Escape')
        page.set_viewport_size({'width':1440,'height':1000})
        page.locator('#department-trigger').click()
        page.get_by_role('combobox',name='Search departments').fill('Electrical')
        page.get_by_role('option',name='Electrical Engineering',exact=False).click()
        expect(page.locator('#academic-subject')).to_have_value('')
        page.locator('#subject-trigger').click()
        page.get_by_role('combobox',name='Search or enter a custom subject').fill('Power grid resilience')
        page.get_by_role('option',name='Use custom subject: Power grid resilience').click()
        checks.append('Grouped custom dropdowns: resets, custom entry, keyboard, empty results, themes and viewport bounds')
        page.locator('[data-brief="mode"]').click()
        expect(page.locator('[data-brief="mode"]')).to_have_attribute('aria-expanded','true')
        page.keyboard.press('Escape')
        expect(page.locator('[data-brief="mode"]')).to_have_attribute('aria-expanded','false')
        checks.append('Preference popover keyboard dismissal')
        holder = {}
        def transport(ws):
            def received(raw):
                request = json.loads(raw)
                holder['request'] = request
                record = {'id':'academic-browser-fixture','question':request['task'],'mode':'quick',
                          'status':'complete','answer':'# Academic report\n\nEvidence from [Example](https://example.org/paper).',
                          'sources':{'https://example.org/paper':{'title':'Example evidence','retrieved':True}},
                          'events':[],'figures':[],'chatMessages':[],'duration':1}
                holder['record'] = record
                ws.send(json.dumps({'type':'started','id':record['id']}))
                ws.send(json.dumps({'type':'report','output':record['answer']}))
                ws.send(json.dumps({'type':'done','record':record}))
            ws.on_message(received)
        page.route_web_socket('**/ws/orbit', transport)
        page.locator('#topic-input').fill('Explain resilient electrical power grids')
        page.locator('#research-submit').click()
        expect(page.locator('#report-screen')).to_be_visible(timeout=15000)
        assert holder['request']['department'] == 'Electrical Engineering'
        assert holder['request']['subject'] == 'Power grid resilience'
        checks.append('Academic structured payload and dependent subject catalog')
        expect(page.locator('#report-screen')).to_be_visible(timeout=10000)
        expect(page.locator('#side-chat')).to_be_visible()
        assert 'nav-collapsed' in page.locator('.report-shell').get_attribute('class')
        checks.append('Assistant opens and outline collapses')
        page.locator('#chat-input').fill('Unsent draft retained')
        page.locator('#open-lens').click()
        page.get_by_label('Search report sources').fill('example')
        page.get_by_label('Filter evidence sources').select_option('cited')
        page.locator('#toggle-assistant').click()
        expect(page.locator('#chat-input')).to_have_value('Unsent draft retained')
        page.locator('#open-lens').click()
        expect(page.get_by_label('Search report sources')).to_have_value('example')
        expect(page.get_by_label('Filter evidence sources')).to_have_value('cited')
        checks.append('Lens filters and Assistant draft survive view switching')
        answer={'id':'answer-fixture','role':'assistant','content':'Streamed evidence answer.'}
        def chat_stream(route):
            holder['record']['chatMessages']=[{'role':'user','content':'Explain'},answer]
            route.fulfill(content_type='application/x-ndjson',body='\n'.join(json.dumps(e) for e in [
                {'type':'delta','content':'Streamed evidence '},{'type':'delta','content':'answer.'},
                {'type':'done','answer':answer}])+'\n')
        page.route('**/api/orbit/reports/academic-browser-fixture/chat/stream', chat_stream)
        page.route('**/api/orbit/reports/academic-browser-fixture', lambda route: route.fulfill(json=holder['record']))
        page.locator('#toggle-assistant').click()
        page.locator('#chat-input').fill('Explain')
        page.locator('#chat-send').click()
        expect(page.locator('.chat-message.assistant')).to_contain_text('Streamed evidence answer.')
        expect(page.locator('#chat-send')).to_be_enabled()
        checks.append('Streaming Assistant renders and restores composer')
        assert page.locator('#assistant-mode,#chat-attachment').count()==0
        page.locator('#chat-send').click()
        expect(page.locator('#chat-status')).to_contain_text('Enter a question')
        page.unroute('**/api/orbit/reports/academic-browser-fixture/chat/stream')
        page.route('**/api/orbit/reports/academic-browser-fixture/chat/stream',lambda route:route.abort('failed'))
        page.locator('#chat-input').fill('Retry this report question')
        page.locator('#chat-send').click()
        expect(page.locator('#chat-retry')).to_be_visible()
        expect(page.locator('#chat-send')).to_be_enabled()
        expect(page.locator('#chat-input')).to_have_value('Retry this report question')
        checks.append('Report-only Assistant, empty question and network failure recovery')
        page.locator('#chat-input').fill('')
        page.locator('#chat-status').evaluate('(e)=>e.textContent=""')
        page.locator('#chat-retry').evaluate('(e)=>e.hidden=true')
        for theme in ['dark','light']:
            for width,height in [(1440,1000),(820,1180),(390,844)]:
                page.set_viewport_size({'width':width,'height':height})
                page.evaluate('(theme)=>{document.documentElement.dataset.theme=theme}',theme)
                page.wait_for_timeout(150)
                page.locator('#toggle-assistant').click()
                if width==390:
                    assert page.locator('#top-nav').evaluate('(e)=>getComputedStyle(e).visibility') == 'hidden'
                    assert page.locator('#top-nav').evaluate('(e)=>getComputedStyle(e).opacity') == '0'
                page.screenshot(path=str(OUT/f'assistant-{theme}-{width}.png'),full_page=True)
                page.locator('#close-assistant').click()
        checks.append('Assistant dark/light desktop/tablet/mobile screenshots')
        for theme in ['dark','light']:
            for width,height in [(1440,1000),(820,1180),(390,844)]:
                page.set_viewport_size({'width':width,'height':height})
                page.evaluate('(theme)=>{document.documentElement.dataset.theme=theme}',theme)
                page.screenshot(path=str(OUT/f'report-{theme}-{width}.png'),full_page=True)
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),(theme,width)
                if theme == 'light':
                    assert page.locator('#report-markdown p').evaluate('(e)=>getComputedStyle(e).color') == page.locator('#report-markdown').evaluate('(e)=>getComputedStyle(e).color')
        checks.append('Report: dark/light desktop/tablet/mobile without horizontal overflow')
        page.reload()
        for theme in ['dark','light']:
            for width,height in [(1440,1000),(820,1180),(390,844)]:
                page.set_viewport_size({'width':width,'height':height})
                page.evaluate('(theme)=>{document.documentElement.dataset.theme=theme}',theme)
                page.screenshot(path=str(OUT/f'landing-{theme}-{width}.png'),full_page=True)
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),(theme,width)
        checks.append('Landing: dark/light desktop/tablet/mobile without horizontal overflow')
        page.set_viewport_size({'width':1440,'height':1000})
        page.locator('#nav-settings').click()
        expect(page.locator('#dialog-body')).to_contain_text('No approved MCP servers')
        expect(page.locator('#dialog-body')).to_contain_text('Web research remains available')
        page.locator('#dialog-close').click()
        checks.append('Honest MCP empty state')
        # Deterministic speech permission failure; no audio or browser service is invoked.
        speech = browser.new_page()
        speech.add_init_script('''window.SpeechRecognition=class {start(){this.onstart();this.onerror({error:'not-allowed'});this.onend?.()}stop(){this.onend?.()}abort(){this.onend?.()}}''')
        speech.goto(BASE)
        speech.locator('#research-form .voice-control').click()
        expect(speech.locator('#research-form .voice-status')).to_contain_text('Microphone access denied')
        expect(speech.locator('#research-form .voice-control')).to_have_attribute('data-state','idle')
        speech.close()
        unsupported = browser.new_page()
        unsupported.add_init_script('window.SpeechRecognition=undefined;window.webkitSpeechRecognition=undefined')
        unsupported.goto(BASE)
        expect(unsupported.locator('#research-form .voice-control')).to_be_disabled()
        expect(unsupported.locator('#research-form .voice-control')).to_have_attribute('data-state','unsupported')
        unsupported.close()
        checks.append('Simulated microphone permission denial and unsupported-browser fallback')
        voice = browser.new_page(reduced_motion='reduce')
        voice.add_init_script('''window.voiceAborted=false;window.SpeechRecognition=class {start(){window.voiceSession=this;this.onstart()}stop(){window.voiceStopped=true}abort(){window.voiceAborted=true}}''')
        voice.goto(BASE)
        voice.locator('#topic-input').fill('Existing research question')
        mic=voice.locator('#research-form .voice-control')
        mic.click();expect(mic).to_have_attribute('data-state','listening')
        mic.click();expect(mic).to_have_attribute('data-state','processing')
        voice.evaluate('''()=>{const r=[{transcript:'with spoken context'}];r.isFinal=true;voiceSession.onresult({resultIndex:0,results:[r]});voiceSession.onend?.()}''')
        expect(mic).to_have_attribute('data-state','idle')
        expect(voice.locator('#topic-input')).to_have_value('Existing research question with spoken context')
        assert not voice.locator('#landing-screen').is_hidden()
        mic.click();voice.evaluate("voiceSession.onerror({error:'audio-capture'})")
        expect(voice.locator('#research-form .voice-status')).to_contain_text('No microphone')
        mic.click()
        voice.route_web_socket('**/ws/orbit',lambda ws:ws.on_message(lambda raw:None))
        voice.locator('#research-submit').click()
        assert voice.evaluate('voiceAborted')
        voice.close()
        checks.append('Simulated microphone listening, processing, transcript preservation, device failure and submit cleanup')
        config=page.request.get(BASE+'/api/orbit/config').json()
        recovery=browser.new_page(reduced_motion='reduce')
        recovery.route('**/api/orbit/config',lambda route:route.fulfill(status=503,json={'detail':'fixture unavailable'}))
        recovery.goto(BASE)
        recovery.locator('#department-trigger').click()
        expect(recovery.locator('.academic-empty')).to_contain_text('Catalog unavailable')
        recovery.unroute('**/api/orbit/config')
        recovery.route('**/api/orbit/config',lambda route:route.fulfill(json=config))
        recovery.get_by_role('option',name='Retry catalog').click()
        expect(recovery.locator('.academic-category')).to_have_count(5)
        recovery.close()
        checks.append('Catalog failure preserves general mode and retry recovers')
        assert not errors, errors
        checks.append('No JavaScript runtime errors')
        browser.close()
    result={'checks':checks,'errors':errors,'passed':len(checks)}
    (OUT/'browser-results.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()

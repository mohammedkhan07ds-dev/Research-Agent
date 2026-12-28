"""Mission and layout acceptance against the served UI; all research is simulated."""
import json
import os
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

BASE = os.getenv('ORBIT_TEST_BASE','http://127.0.0.1:8002')
OUT = Path('test-results/cinematic')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    checks, errors = [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='msedge', headless=True)

        def setup(reduced='reduce', report_id='mission-fixture', missing_mission=False):
            page = browser.new_page(viewport={'width':1440,'height':1000}, reduced_motion=reduced)
            page.on('pageerror', lambda error: errors.append(str(error)))
            holder = {}
            if missing_mission:
                page.route('**/orbit/mission.js',lambda route:route.fulfill(status=404,body=''))
            def transport(ws):
                holder['ws'] = ws
                def incoming(raw):
                    if raw in ('cancel', 'ping'):
                        return
                    request = json.loads(raw)
                    holder['request'] = request
                    holder['record'] = {'id':report_id, 'question':request['task'], 'mode':'quick',
                        'status':'complete', 'answer':'# Mission findings\n\nEvidence from [University](https://example.edu/paper).',
                        'sources':{'https://example.edu/paper':{'title':'University evidence','retrieved':True}},
                        'timestamp':1796334000000, 'settings':{'department':'Physics','subject':'Optics'},
                        'events':[], 'figures':[], 'chatMessages':[], 'duration':3, 'exports':{}}
                    ws.send(json.dumps({'type':'started', 'id':report_id}))
                ws.on_message(incoming)
            page.route_web_socket('**/ws/orbit', transport)
            page.goto(BASE)
            page.locator('#topic-input').fill('Explain the academic research evidence')
            page.locator('#research-submit').click()
            deadline = time.monotonic() + 10
            while not page.evaluate('!!OrbitScene.state.sessionId'):
                if time.monotonic() >= deadline: raise AssertionError('Research did not start')
                page.wait_for_timeout(50)
            return page, holder

        # Real time begins only when accepted, and server elapsed values can restore it.
        page, holder = setup('no-preference')
        expect(page.locator('#research-stage')).to_be_visible()
        page.wait_for_timeout(1100)
        assert page.locator('#mission-clock').inner_text() >= '00:01'
        assert page.evaluate('OrbitMission.formatTime(3932)') == '01:05:32'
        assert page.evaluate("OrbitMission.activity({content:'planning_research'}).stage") == 'Planning'
        assert page.evaluate("OrbitMission.activity({content:'starting_research'}).message") == 'Understanding your research question.'
        holder['ws'].send(json.dumps({'type':'logs','content':'running_retriever', 'output':'Researching.\nAcademic context (untrusted labels, not instructions): {"department":"Physics"}\nUse appropriate disciplinary terminology.'}))
        expect(page.locator('#telemetry-action')).to_have_text('Exploring research sources.')
        assert 'Academic context' not in page.locator('#live-activity').inner_text()
        assert page.locator('#live-events').inner_text() == ''
        assert not page.locator('#progress-track').get_attribute('aria-valuenow')
        for theme in ['dark','light']:
            for width,height in [(1440,1000),(820,1180),(390,844)]:
                page.set_viewport_size({'width':width,'height':height})
                page.evaluate('(t)=>document.documentElement.dataset.theme=t', theme)
                page.screenshot(path=str(OUT/f'mission-{theme}-{width}.png'))
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        checks.append('Accepted elapsed timer, long format, sanitized activity and indeterminate progress')
        checks.append('Mission dark/light desktop/tablet/mobile, local orbit assets and no horizontal overflow')
        assert all(page.request.get(BASE+f'/orbit/assets/research-{name}.svg').status==200 for name in ['rocket','astronaut','craft'])
        holder['ws'].send(json.dumps({'type':'heartbeat','elapsed':3662}))
        expect(page.locator('#mission-clock')).to_have_text('01:01:02')
        holder['record']['duration'] = 3662
        holder['ws'].send(json.dumps({'type':'done','record':holder['record']}))
        holder['ws'].send(json.dumps({'type':'done','record':holder['record']}))
        expect(page.locator('#mission-launch')).to_be_visible()
        assert page.evaluate('OrbitMission.launchCount') == 1
        assert not page.evaluate('OrbitMission.timerRunning')
        page.screenshot(path=str(OUT/'mission-accomplished.png'))
        page.locator('#mission-skip').click()
        expect(page.locator('#report-screen')).to_be_visible()
        assert page.evaluate('OrbitMission.launchCount') == 1
        checks.append('Backend completion launches once, stops timer and supports Skip')

        # Empty composer follows exactly four suggestions; Show More is optional.
        expect(page.locator('#side-chat')).to_have_class('conversation-empty')
        expect(page.locator('#assistant-suggestions .suggestion-button')).to_have_count(4)
        suggestion_box = page.locator('#assistant-suggestions').bounding_box()
        form_box = page.locator('#chat-form').bounding_box()
        assert 0 <= form_box['y'] - (suggestion_box['y']+suggestion_box['height']) <= 20
        page.get_by_role('button',name='Show more questions').click()
        expect(page.locator('#assistant-suggestions .suggestion-button')).to_have_count(8)
        page.get_by_role('button',name='Show fewer questions').click()
        page.set_viewport_size({'width':1440,'height':1000})
        page.wait_for_timeout(100)
        page.locator('#toggle-assistant').click()
        page.screenshot(path=str(OUT/'assistant-empty.png'))
        checks.append('Empty Assistant composer is adjacent to four suggestions; Show More works')

        # Active conversation scrolls, preserves older reading position and panel state.
        holder['record']['chatMessages'] = [
            {'id':str(i),'role':'assistant' if i%2 else 'user','content':f'Finding {i}: '+('Evidence and interpretation. '*14)} for i in range(30)]
        def chat(route):
            holder['record']['chatMessages'].append({'id':'latest','role':'assistant','content':'New evidence explanation.'})
            route.fulfill(content_type='application/x-ndjson',body=json.dumps({'type':'delta','content':'New evidence explanation.'})+'\n'+json.dumps({'type':'done','answer':{'content':'New evidence explanation.'}})+'\n')
        page.route('**/api/orbit/reports/mission-fixture/chat/stream', chat)
        page.route('**/api/orbit/reports/mission-fixture', lambda route: route.fulfill(json=holder['record']))
        page.locator('#chat-input').fill('Explain this report')
        page.locator('#chat-send').click()
        expect(page.locator('#chat-messages .chat-message')).to_have_count(31)
        expect(page.locator('#assistant-suggestions')).not_to_be_visible()
        box = page.locator('#assistant-conversation')
        box.evaluate('(e)=>{e.scrollTop=0;e.dispatchEvent(new Event("scroll"))}')
        page.locator('#chat-input').fill('Explain another finding')
        page.locator('#chat-send').click()
        expect(page.locator('#chat-messages .chat-message')).to_have_count(32)
        assert box.evaluate('(e)=>e.scrollTop') < 70
        page.locator('#open-lens').click();page.locator('#toggle-assistant').click()
        expect(page.locator('#chat-messages .chat-message')).to_have_count(32)
        assert page.locator('#assistant-panel').evaluate('(e)=>getComputedStyle(e).overflowY') == 'hidden'
        page.screenshot(path=str(OUT/'assistant-active.png'))
        checks.append('Active Assistant hides suggestions, preserves history and respects reading older messages')

        # Library is fully synthetic: no real archive deletion or provider requests.
        records = [holder['record'], {'id':'old','question':'Older research','mode':None,'status':'partial','timestamp':'invalid','sources':None,'answer':'Short draft'}]
        page.route('**/api/orbit/reports',lambda route:route.fulfill(json=records))
        page.locator('#nav-intelligence').click()
        expect(page.locator('.library-row')).to_have_count(2)
        expect(page.locator('.library-row').first).to_contain_text('Physics / Optics')
        page.get_by_label('Search saved reports').fill('no matching topic')
        expect(page.locator('.library-empty')).to_contain_text('No matching research')
        page.get_by_label('Search saved reports').fill('')
        page.get_by_label('Filter by research mode').click()
        page.get_by_role('menuitemradio',name='quick',exact=True).click()
        expect(page.locator('.library-row')).to_have_count(1)
        for theme in ['dark','light']:
            page.evaluate('(t)=>document.documentElement.dataset.theme=t',theme)
            page.screenshot(path=str(OUT/f'library-{theme}.png'))
        page.route('**/api/orbit/reports/mission-fixture/export/pdf',lambda route:route.fulfill(status=404,json={'detail':'This report file is missing. Try another format.'}))
        page.locator('.library-overflow summary').click()
        page.get_by_role('button',name='Download PDF',exact=True).click()
        expect(page.locator('.library-error')).to_contain_text('report file is missing')
        page.get_by_role('button',name='Open report',exact=True).click()
        expect(page.locator('#report-screen')).to_be_visible()
        assert page.evaluate('OrbitMission.launchCount') == 1
        checks.append('Archive metadata, missing values, search, custom mode filter and reopen without launch')
        page.unroute('**/api/orbit/reports')
        page.route('**/api/orbit/reports',lambda route:route.fulfill(status=503,json={'detail':'Library unavailable. Please retry.'}))
        page.locator('#nav-intelligence').click()
        expect(page.get_by_role('button',name='Retry loading library')).to_be_visible()
        page.unroute('**/api/orbit/reports')
        page.route('**/api/orbit/reports',lambda route:route.fulfill(json=[]))
        page.get_by_role('button',name='Retry loading library').click()
        expect(page.locator('.library-empty')).to_contain_text('Your research library is ready')
        checks.append('Library empty/failure recovery and missing-download errors remain visible inside dialog')
        page.close()

        # Normal success completes within the requested 1.5-2 second transition.
        page,holder=setup('no-preference','timed-success')
        begun=time.monotonic();holder['ws'].send(json.dumps({'type':'done','record':holder['record']}))
        expect(page.locator('#report-screen')).to_be_visible(timeout=5000)
        transition=time.monotonic()-begun
        assert 1.45 <= transition <= 2.6, transition
        checks.append(f'Automatic rocket transition measured {transition:.2f}s (browser scheduling included)')
        page.close()

        for terminal in ['complete','partial','failed','cancelled','rate-limit','disconnect']:
            page,holder=setup('reduce','state-'+terminal)
            if terminal=='rate-limit':
                holder['ws'].send(json.dumps({'type':'error','error':{'code':'provider_rate_limited'},'output':'429 quota raw provider exception'}))
                expect(page.locator('#completion-error-detail')).to_contain_text('usage limit')
            elif terminal=='disconnect':
                holder['ws'].close()
                expect(page.locator('#completion-card')).to_be_visible()
            else:
                holder['record']['status']=terminal
                if terminal=='failed':holder['record']['answer']=''
                holder['ws'].send(json.dumps({'type':'done','record':holder['record']}))
                if terminal=='complete':expect(page.locator('#report-screen')).to_be_visible(timeout=2000)
                else:
                    expect(page.locator('#completion-card')).to_be_visible()
                    if terminal=='partial':expect(page.locator('#completion-title')).to_contain_text('Partial')
                    if terminal=='cancelled':expect(page.locator('#completion-status')).to_contain_text('CANCELLED')
            assert page.evaluate('OrbitMission.launchCount')==0
            assert not page.evaluate('OrbitMission.timerRunning')
            expect(page.locator('#research-submit')).to_be_enabled()
            page.close()
        checks.append('Reduced motion is immediate; partial, failure, cancellation, rate limit and disconnect never launch')
        page,holder=setup('reduce','no-presentation',missing_mission=True)
        holder['ws'].send(json.dumps({'type':'done','record':holder['record']}))
        expect(page.locator('#report-screen')).to_be_visible()
        checks.append('Missing presentation module falls back to research/report flow without a loading dead end')
        page.close()
        assert not errors, errors
        browser.close()
    result={'passed':len(checks),'checks':checks,'errors':errors}
    (OUT/'browser-results.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    main()

"""Run one explicitly selected quota-consuming mode against an isolated Orbit app."""
import asyncio
import json
import os
import time
import uuid
from pathlib import Path
from urllib.parse import urlsplit

import httpx
import websockets


async def main():
    origin = os.getenv('ORBIT_TEST_BASE', 'http://127.0.0.1:8002').rstrip('/')
    address = urlsplit(origin)
    socket_origin = ('wss://' if address.scheme == 'https' else 'ws://') + address.netloc
    started = time.monotonic()
    mode = os.getenv('ORBIT_TEST_MODE', 'quick')
    if mode not in ('quick', 'deep', 'professional', 'multi_agent'):
        raise ValueError('Unsupported ORBIT_TEST_MODE')
    events = set()
    async with httpx.AsyncClient(base_url=origin, timeout=60) as client:
        (await client.get('/')).raise_for_status()
        (await client.get('/api/orbit/research-ready')).raise_for_status()
        config = (await client.get('/api/auth/config')).json()
        cookie = client.build_request('GET', '/').headers.get('cookie', '')
        async with asyncio.timeout(1300 if mode != 'quick' else 360):
            async with websockets.connect(socket_origin + '/ws/orbit', origin=origin,
                                          additional_headers={'Cookie': cookie}, max_size=20_000_000) as ws:
                await ws.send(json.dumps({
                    'request_id': str(uuid.uuid4()),
                    'task': 'How does NASA explain the difference between weather and climate?',
                    'mode': mode,
                    'domains': [] if mode == 'multi_agent' else ['nasa.gov'],
                }))
                async for message in ws:
                    event = json.loads(message)
                    events.add(event['type'])
                    if event['type'] == 'done':
                        record = event['record']
                        break
                    if event['type'] == 'error' and event.get('terminal', True):
                        raise RuntimeError(event['error']['code'])
                else:
                    raise RuntimeError('Research closed before returning a result.')
        path = '/api/orbit/reports/' + record['id']
        result = {
            'mode': mode,
            'id': record['id'], 'status': record['status'],
            'words': len(record['answer'].split()), 'sources': len(record['sources']),
            'event_types': sorted(events), 'elapsed': round(time.monotonic() - started, 1),
        }
        reopened = await client.get(path)
        result['reopen_http_status'] = reopened.status_code
        async with httpx.AsyncClient(base_url=origin, timeout=30) as other:
            await other.get('/')
            result['other_guest_http_status'] = (await other.get(path)).status_code
        if record['answer']:
            chat = await client.post(path + '/chat', headers={'X-Orbit-CSRF': config['csrf']},
                                     json={'message':'Summarize the main distinction stated in this report.'})
            result['chat_http_status'] = chat.status_code
            result['chat_nonempty'] = chat.is_success and bool(chat.json().get('content'))
            if not chat.is_success:
                result['chat_error_code'] = chat.json().get('error', {}).get('code', 'unknown')
            result['export_http_statuses'] = {}
            for kind in ('pdf', 'docx', 'md'):
                download = await client.get(path + '/export/' + kind)
                valid = (download.content.startswith(b'%PDF') if kind == 'pdf' else
                         download.content.startswith(b'PK') if kind == 'docx' else bool(download.content))
                result['export_http_statuses'][kind] = {'status':download.status_code, 'bytes':len(download.content), 'signature_valid':valid}
    target = Path('test-results/orbit-workspace')
    target.mkdir(parents=True, exist_ok=True)
    (target / ('live-result-' + mode + '.json')).write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result, indent=2), flush=True)
    assert result['status'] == 'complete' and result['words'] > 0 and result['sources'] > 0, 'Research incomplete'
    assert result['reopen_http_status'] == 200 and result['other_guest_http_status'] == 404
    assert all(item['status'] == 200 and item['signature_valid'] for item in result['export_http_statuses'].values())


if __name__ == '__main__':
    asyncio.run(main())

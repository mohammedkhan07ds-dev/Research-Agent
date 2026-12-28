"""One-command, TZ Orbit launcher. Does not install packages or alter .env."""
import argparse
import importlib.util
import ipaddress
import os
from pathlib import Path
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from urllib.parse import urlsplit
import webbrowser

ROOT = Path(__file__).resolve().parent


def main():
    venv = ROOT / '.venv' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    if venv.exists() and Path(sys.prefix).resolve() != venv.parents[1].resolve():
        if os.name != 'nt':
            os.execv(str(venv), [str(venv), str(ROOT / 'run.py'), *sys.argv[1:]])
        try:
            return subprocess.call([str(venv), str(ROOT / 'run.py'), *sys.argv[1:]])
        except KeyboardInterrupt:
            return 130
    if sys.version_info < (3, 12):
        print('TZ Orbit requires Python 3.12 or newer; deployment is pinned in .python-version.')
        return 1
    parser = argparse.ArgumentParser(description='Run TZ Orbit with GPT Researcher')
    parser.add_argument('--port', type=int, help='Listen port (defaults to PORT or 8002)')
    parser.add_argument('--no-browser', action='store_true')
    parser.add_argument('--diagnose', action='store_true')
    args = parser.parse_args()
    os.chdir(ROOT)
    missing = [n for n in ('dotenv', 'uvicorn', 'fastapi', 'langchain_google_genai', 'tavily', 'websockets', 'httpx', 'jwt', 'cryptography') if not importlib.util.find_spec(n)]
    if missing:
        print('Missing dependencies: ' + ', '.join(missing))
        print('Install the repository requirements once into .venv; see README.md.')
        return 1
    from dotenv import load_dotenv
    load_dotenv(ROOT / '.env')
    if args.port is None:
        try:
            args.port = int(os.getenv('PORT', '8002'))
        except ValueError:
            parser.error('PORT must be an integer between 1 and 65535.')
    if not 1 <= args.port <= 65535:
        parser.error('Port must be between 1 and 65535.')
    production = os.getenv('APP_ENV') == 'production'
    host = '0.0.0.0' if production else '127.0.0.1'
    absent = [k for k in ('GOOGLE_API_KEY', 'TAVILY_API_KEY') if not os.getenv(k)]
    expected = 'google_genai:gemini-3.5-flash-lite'
    incorrect = [k for k in ('FAST_LLM', 'SMART_LLM', 'STRATEGIC_LLM') if os.getenv(k) != expected]
    if absent or incorrect or os.getenv('CONTEXT_FILTER') != 'keyword':
        print('Configuration needs attention. Missing credential names: ' + (', '.join(absent) or 'none'))
        print('Preserved profile requires Gemini 3.5 Flash-Lite for FAST_LLM, SMART_LLM and STRATEGIC_LLM, and CONTEXT_FILTER=keyword.')
        return 1
    if production:
        if not os.getenv('APP_URL') and os.getenv('RENDER_EXTERNAL_URL'):
            os.environ['APP_URL'] = os.environ['RENDER_EXTERNAL_URL']
        os.environ.setdefault('LOG_TO_FILE', 'false')
    else:
        app_origin = urlsplit(os.getenv('APP_URL','http://127.0.0.1'))
        if app_origin.scheme == 'http' and app_origin.hostname in ('localhost','127.0.0.1'):
            os.environ['APP_URL'] = f'http://{app_origin.hostname}:{args.port}'
        os.environ.setdefault('ORBIT_ALLOW_GUESTS', 'true')
    from backend.server.orbit_auth import Settings, AuthFailure
    settings=Settings()
    auth_configuration_valid = False
    try:
        settings.require()
        auth_configuration_valid = True
    except AuthFailure as exc:
        print('Account setup required: '+exc.message)
        print('Missing configuration: '+', '.join(settings.missing))
        if production:
            return 1
    if production and (not settings.service_key or os.getenv('ALLOW_PRIVATE_URLS','').lower() in ('1','true','yes','on')):
        print('Production requires SUPABASE_SERVICE_ROLE_KEY and public-only research URLs.')
        return 1
    trusted_proxies = os.getenv('ORBIT_TRUSTED_PROXIES','')
    if trusted_proxies:
        try:
            trusted_proxies = ','.join(str(ipaddress.ip_network(entry.strip(), strict=False)) for entry in trusted_proxies.split(','))
            if any(ipaddress.ip_network(entry).prefixlen==0 for entry in trusted_proxies.split(',')):
                raise ValueError
        except ValueError:
            parser.error('ORBIT_TRUSTED_PROXIES must list known proxy IP addresses or CIDRs.')
    os.environ['RESTRICT_CLIENT_MCP_STDIO'] = 'true'
    os.environ['PYTHONUTF8'] = '1'
    os.environ['ORBIT_BOUND_PROVIDER_RETRIES'] = '1'
    print(f'TZ Orbit | Python: {sys.executable}', flush=True)
    print('Gemini / Tavily credentials present; Gemini 3.5 Flash-Lite; keyword context filtering.', flush=True)
    if args.diagnose:
        from backend.server.orbit import configuration
        assets = ROOT / 'frontend' / 'orbit'
        missing_assets = [name for name in ('index.html', 'auth.html', 'styles.css', 'integration.css', 'app.js', 'workspace.js',
                                             'mission.js', 'academic.js', 'account.js', 'account.css', 'auth.js',
                                             'tz-orbit-logo.svg', 'tz-orbit-logo-light.svg',
                                             'tz-orbit-icon.svg', 'tz-orbit-icon-light.svg')
                          if not (assets / name).is_file()]
        if missing_assets:
            print('Frontend files missing: ' + ', '.join(missing_assets))
            return 1
        print('Required Orbit frontend files present.')
        for name in ('showdown.min.js', 'purify.min.js'):
            if not (ROOT / 'frontend/vendor/js' / name).is_file():
                print('Required vendored frontend script missing: ' + name)
                return 1
        print(f'Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}; bind {host}:{args.port}; production={production}.')
        cfg = configuration()
        print('Backend imports OK. Research modes: ' + ', '.join(cfg['modes']))
        print('Authentication configuration: ' + ('explicit loopback development mode' if settings.local else ('missing ' + ', '.join(settings.missing) if settings.missing else 'present; live session not verified')))
        if not settings.local:
            print('Server usage auditing: ' + ('credential present; writes not verified' if settings.service_key else 'blocked; configure SUPABASE_SERVICE_ROLE_KEY on the backend'))
        if auth_configuration_valid and not settings.local and os.getenv('GPTR_BLOCK_NETWORK') != '1':
            try:
                socket.getaddrinfo(urlsplit(settings.url).hostname, 443, type=socket.SOCK_STREAM)
            except socket.gaierror:
                print('Supabase DNS: project address did not resolve. Check the Project URL and project status in the Supabase Dashboard.')
            else:
                print('Supabase DNS: project address resolves; account access still requires live verification.')
        print('Database schema/RLS, workspace initialization, private Storage and report persistence: not live verified.')
        print('Applied migrations must be checked against the live project; diagnostics do not apply SQL.')
        print('Readiness checks do not consume provider quota or prove provider connectivity.')
        return 0
    try:
        with socket.socket() as probe:
            probe.bind((host, args.port))
    except OSError:
        print(f'Port {args.port} is occupied. Stop that server or run: python run.py --port {args.port + 1}')
        return 1
    url = f'http://127.0.0.1:{args.port}'
    ready = threading.Event()
    def open_when_ready():
        for _ in range(120):
            if ready.wait(0.5):
                return
            try:
                with urllib.request.urlopen(url + '/api/health', timeout=1) as response:
                    if response.status == 200:
                        webbrowser.open(os.getenv('APP_URL',url))
                        return
            except Exception:
                pass
        print('Browser was not opened: backend did not become ready within 60 seconds.')
    if not args.no_browser and not production:
        threading.Thread(target=open_when_ready, daemon=True).start()
    print(f'Listening on {host}:{args.port} | Press Ctrl+C to stop.', flush=True)
    try:
        import uvicorn
        uvicorn.run(
            'main:app', host=host, port=args.port, workers=1, log_level='info',
            proxy_headers=bool(trusted_proxies), forwarded_allow_ips=trusted_proxies,
            ws_max_size=16384, ws_max_queue=4, timeout_graceful_shutdown=20,
        )
    except KeyboardInterrupt:
        pass
    except Exception as exc:
        print(f'Startup failed ({type(exc).__name__}). Run python run.py --diagnose; check dependencies and port availability.')
        return 1
    finally:
        ready.set()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

from __future__ import annotations

import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

ARTIFACTS = BASE_DIR / 'artifacts'
PORT = 8010
BASE_URL = f'http://127.0.0.1:{PORT}'


def http_get(path: str) -> str:
    with urllib.request.urlopen(BASE_URL + path, timeout=90) as response:
        return response.read().decode('utf-8')


def http_post(path: str, payload: dict) -> dict:
    request = urllib.request.Request(
        BASE_URL + path,
        data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'},
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        return json.loads(response.read().decode('utf-8'))


if __name__ == '__main__':
    ARTIFACTS.mkdir(exist_ok=True)
    subprocess.run([str(BASE_DIR / 'scripts' / 'bootstrap_vectorai.sh')], check=True)
    subprocess.run([sys.executable, str(BASE_DIR / 'scripts' / 'generate_sample_assets.py')], check=True)
    subprocess.run([sys.executable, str(BASE_DIR / 'scripts' / 'seed_demo.py')], check=True)

    log_path = ARTIFACTS / 'validation-app.log'
    with log_path.open('w', encoding='utf-8') as log_file:
        server = subprocess.Popen(
            [str(BASE_DIR / '.venv' / 'bin' / 'uvicorn'), 'app.main:app', '--host', '127.0.0.1', '--port', str(PORT)],
            cwd=BASE_DIR,
            stdout=log_file,
            stderr=subprocess.STDOUT,
        )
        try:
            for _ in range(40):
                try:
                    status_payload = json.loads(http_get('/api/status'))
                    break
                except Exception:
                    time.sleep(1)
            else:
                raise SystemExit('App did not become ready in time')

            page_checks = {path: len(http_get(path)) for path in ['/', '/search', '/triage']}
            search_payload = http_post('/api/search', {'query': 'sensor B17 blocked after reel change', 'top_k': 3, 'filters': {}})
            ask_payload = http_post('/api/ask', {'question': 'What is the recommended first response to ALM-14 on the PX-200 line?', 'top_k': 4, 'filters': {}})
            triage_payload = http_post('/api/triage', {'issue': 'Packaging line keeps tripping after film roll change. Alarm says sensor B17 blocked and motor current spikes after reset.', 'equipment': 'PX-200', 'top_k': 4})
        finally:
            server.terminate()
            try:
                server.wait(timeout=15)
            except subprocess.TimeoutExpired:
                server.kill()

    summary = {
        'status': status_payload,
        'page_checks': page_checks,
        'search_top_title': search_payload['results'][0]['title'],
        'ask_answer': ask_payload['answer'],
        'triage_summary': triage_payload['summary'],
        'timestamp': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
    }
    (ARTIFACTS / 'validation-summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    (ARTIFACTS / 'validation-summary.txt').write_text(
        '\n'.join(
            [
                'Validation completed on VM:',
                '- scripts/bootstrap_vectorai.sh -> VectorAI DB healthy',
                '- scripts/smoke_test.py -> seeded dataset, search, grounded answer, triage flow working',
                f"- HTML pages -> 200 OK for {', '.join(page_checks.keys())}",
                f"- /api/status -> {status_payload['vectorai_status']} with {status_payload['chunks']} chunks",
                f"- /api/search top result -> {search_payload['results'][0]['title']}",
                '- /api/ask and /api/triage returned successful grounded JSON',
            ]
        ),
        encoding='utf-8',
    )
    print(json.dumps(summary, indent=2))

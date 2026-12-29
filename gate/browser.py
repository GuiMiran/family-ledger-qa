"""Mobile and desktop screens against the real API. Run after journey.py with the same families."""
import os
import shutil
import sys
import uuid
from pathlib import Path

import httpx
from playwright.sync_api import expect, sync_playwright

from journey import receipt, token

base, family = os.environ['QA_BASE_URL'], os.environ['QA_FAMILY_A']
access = token(os.environ['QA_JWT_SECRET'], family)
shots = Path(os.environ['QA_SCREENSHOTS'])
shots.mkdir(parents=True, exist_ok=True)
text = 'QA SCREEN ' + uuid.uuid4().hex[:8].upper()
headers = {'Authorization': 'Bearer ' + access, 'Idempotency-Key': text}
httpx.post(base + '/api/v1/receipts', json=receipt(text), headers=headers, timeout=30).raise_for_status()
fragment = 'invite=' + os.environ['QA_INVITATION'] if os.environ.get('QA_INVITATION') else 'token=' + access

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('UI_BROWSER_EXECUTABLE')
                                or shutil.which('google-chrome') or shutil.which('chromium'), args=['--no-sandbox'])
    page = browser.new_page(viewport={'width': 390, 'height': 844})
    errors, failed = [], []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.on('response', lambda r: failed.append(f'{r.status} {r.url}') if r.status >= 400 else None)
    page.goto(f'{base}/#{fragment}')
    expect(page.get_by_role('heading', name='Tu casa, en orden.')).to_be_visible(timeout=30000)
    assert '#' not in page.url, 'The access secret stayed in the address bar'
    expect(page.get_by_text('tickets confirmados').first).to_be_visible()
    for width, name in ((390, 'mobile'), (1280, 'desktop')):
        page.set_viewport_size({'width': width, 'height': 844})
        for view in ('Inicio', 'Despensa', 'Ahorro'):
            page.get_by_role('button', name=view, exact=True).click()
            if view == 'Despensa':
                expect(page.get_by_text(text).first).to_be_visible()
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'{view} overflows at {width}px'
            page.screenshot(path=str(shots / f'{name}-{view.lower()}.png'), full_page=True)
    assert page.evaluate('localStorage.length === 0 && sessionStorage.length === 0'), 'Access was stored in the browser'
    assert not errors and not failed, (errors, failed)
    browser.close()
print('BROWSER PASS')
sys.exit(0)

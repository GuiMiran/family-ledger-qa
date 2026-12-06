import json, secrets, subprocess, sys, uuid
from decimal import Decimal
from pathlib import Path

TARGET = '560d3a2643d4c38d2ec14dac791776fbb02722b0'
EXPECTED = dict(S=[201,True], R=[201,True,200,True,200,True],
                C=[409,200,True,200,True], F=[404,200,True,201,True])

def decide(rows):
    if set(rows)-set(EXPECTED):
        return 'INVALID_EVIDENCE'
    if any(json.dumps(value)!=json.dumps(EXPECTED[key]) for key,value in rows.items()):
        return 'FAIL'
    return 'PASS' if rows.keys()==EXPECTED.keys() else 'NO_EVIDENCE'

def observe(rows):
    from fastapi.testclient import TestClient
    from app.main import create_app
    from app.core.auth import issue_family_token
    from app.infrastructure.db.orm import Family, Supermarket
    secret = secrets.token_hex(32)
    api = create_app('sqlite://',secret,initialize_schema=True)
    with api.state.sessions.begin() as db:
        a,b = Family(name='Synthetic A'),Family(name='Synthetic B')
        db.add_all([a,b,Supermarket(name='QA',parser_key='synthetic')])
        db.flush()
        headers = [{'Authorization':'Bearer '+issue_family_token(secret,x.id),
                    'Idempotency-Key':'qa-retry-001'} for x in (a,b)]
    line = dict(line_number=1,raw_text='QA apples',description='QA apples',quantity='2',
                unit='unit',unit_price='2.00',line_total='4.00',confidence=1)
    body = dict(supermarket_key='synthetic',purchase_date='2026-11-07',total_amount='4.00',
                total_vat='0.00',pending_fields=[],overall_confidence=1,lines=[line])
    url='/api/v1/receipts'
    with TestClient(api,raise_server_exceptions=False,follow_redirects=False) as client:
        def post(i):
            return client.post(url,json=body,headers=headers[i])
        first=post(0)
        rid=first.json().get('id') if first.status_code==201 else None
        rows['S']=[first.status_code,bool(rid)]
        if not rid:
            return
        def readback():
            receipts=client.get(url,headers=headers[0])
            totals=client.get('/api/v1/analytics',headers=headers[0])
            return [receipts.status_code,receipts.status_code==200 and
                    [x['id'] for x in receipts.json()]==[rid],totals.status_code,
                    totals.status_code==200 and Decimal(str(totals.json()['confirmed_total']))==4]
        retry=post(0)
        rows['R']=[retry.status_code,retry.content==first.content or
                   (retry.status_code==201 and retry.json()==first.json()),*readback()]
        line['description']='Changed valid item'
        rows['C']=[post(0).status_code,*readback()]
        line['description']='QA apples'
        hidden=client.get(url+'/'+rid,headers=headers[1])
        empty=client.get(url,headers=headers[1])
        own=post(1)
        other=own.json().get('id') if own.status_code==201 else None
        rows['F']=[hidden.status_code,empty.status_code,empty.status_code==200 and empty.json()==[],
                   own.status_code,bool(other and other!=rid)]

if __name__=='__main__':
    report=dict(run=str(uuid.uuid4()),requirement='BR-008',scope='partial ASGI SQLite',observed={},expected=EXPECTED)
    try:
        import app.main
        root=Path(app.main.__file__).resolve().parents[1]
        def git(*args):
            return subprocess.check_output(['git','-C',str(root),*args],text=True).strip()
        report.update(target=git('rev-parse','HEAD'),qa=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip())
        if report['target']!=TARGET or git('status','--porcelain','--untracked-files=no'):
            report['decision']='INVALID_EVIDENCE'
        else:
            observe(report['observed'])
            report['decision']=decide(report['observed'])
    except Exception as exc:
        report.update(decision='NO_EVIDENCE',error=type(exc).__name__)
    print(json.dumps(report,indent=2))
    sys.exit(0 if report['decision']=='PASS' else 1)

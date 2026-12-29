"""Black-box HTTP journey against a running Family Ledger. Synthetic families only.

Expected results are written here on purpose; nothing is imported from the product.
"""
import argparse
import concurrent.futures
import json
import os
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import httpx
import jwt

REQUIRED = ('health', 'access_rejected', 'receipt_saved', 'retry_not_duplicated',
            'changed_retry_rejected', 'simultaneous_retries', 'families_isolated',
            'inventory_matches', 'product_review')


def token(secret, family):
    now = datetime.now(timezone.utc)
    return jwt.encode({'sub': family, 'family_id': family, 'iss': 'family-ledger-admin',
                       'aud': 'family-ledger', 'iat': now, 'exp': now + timedelta(minutes=15)},
                      secret, algorithm='HS256')


def receipt(text, *, quantity='2', total='4.00'):
    price = format(Decimal(total) / Decimal(quantity), '.2f')
    return {'supermarket_key': 'mercadona', 'purchase_date': '2026-11-07', 'total_amount': total,
            'total_vat': '0.00', 'pending_fields': [], 'overall_confidence': 1,
            'lines': [{'line_number': 1, 'raw_text': text, 'description': text, 'quantity': quantity,
                       'unit': 'unit', 'unit_price': price, 'line_total': total, 'confidence': 1}]}


class Journey:
    def __init__(self, client, secret, family_a, family_b, version=None, invitation=None):
        self.client, self.version, self.invitation = client, version, invitation
        self.a = {'Authorization': 'Bearer ' + token(secret, family_a)}
        self.b = {'Authorization': 'Bearer ' + token(secret, family_b)}
        self.run = uuid.uuid4().hex[:10].upper()
        # Integration keeps its data and the product recognises similar texts: share almost nothing between runs.
        self.text, self.race_text = ('QA ' + (uuid.uuid4().hex + uuid.uuid4().hex)[:48].upper() for _ in range(2))
        self.results = {}

    def get(self, path, who, **params):
        return self.client.get('/api/v1/' + path, headers=who, params=params)

    def post(self, body, who, key):
        return self.client.post('/api/v1/receipts', json=body, headers={**who, 'Idempotency-Key': key})

    def ids(self, who):
        found, offset = [], 0
        while True:
            page = self.get('receipts', who, limit=100, offset=offset)
            page.raise_for_status()
            found += [row['id'] for row in page.json()]
            if len(page.json()) < 100:
                return found
            offset += 100

    def stock(self, who, text):
        found, offset = [], 0
        while True:
            page = self.get('inventory', who, limit=100, offset=offset)
            page.raise_for_status()
            items = page.json()['items']
            found += [Decimal(row['quantity']) for row in items if row['description'] == text]
            if len(items) < 100:
                return found
            offset += 100

    def total(self, who):
        answer = self.get('analytics', who)
        answer.raise_for_status()
        return Decimal(str(answer.json()['confirmed_total']))

    def check(self, name, ok, seen):
        self.results[name] = {'ok': bool(ok), 'seen': seen}

    def execute(self):
        health = self.client.get('/health')
        version = self.client.get('/openapi.json').json()['info']['version']
        page = self.client.get('/')
        self.check('health', health.status_code == 200 and health.json() == {'status': 'ok'}
                   and page.status_code == 200 and '<div id="root"' in page.text
                   and (self.version is None or version == self.version),
                   {'health': health.status_code, 'page': page.status_code, 'version': version,
                    'expected_version': self.version})

        forged = {'Authorization': 'Bearer ' + token('0' * 64, str(uuid.uuid4()))}
        denied = [self.get(path, who).status_code
                  for path in ('receipts', 'inventory', 'analytics', 'dashboard', 'shopping/profile', 'product-reviews')
                  for who in ({}, forged)]
        self.check('access_rejected', set(denied) == {401}, denied)

        text, key = self.text, 'qa-' + self.run
        before_ids, before_total = self.ids(self.a), self.total(self.a)
        first = self.post(receipt(text), self.a, key)
        rid = first.json().get('id') if first.status_code == 201 else None
        self.check('receipt_saved', rid and self.total(self.a) - before_total == 4, first.status_code)

        def unchanged():
            return (sorted(self.ids(self.a)) == sorted(before_ids + [rid])
                    and self.total(self.a) - before_total == 4)

        retry = self.post(receipt(text), self.a, key)
        self.check('retry_not_duplicated', rid and retry.status_code == 201
                   and retry.json().get('id') == rid and unchanged(), retry.status_code)
        changed = self.post(receipt(text + ' CHANGED'), self.a, key)
        self.check('changed_retry_rejected', rid and changed.status_code == 409 and unchanged(), changed.status_code)

        race_text = self.race_text
        race_ids, race_total = self.ids(self.a), self.total(self.a)
        with concurrent.futures.ThreadPoolExecutor(6) as pool:
            answers = list(pool.map(lambda _: self.post(receipt(race_text), self.a, key + '-race'), range(6)))
        saved = {answer.json().get('id') for answer in answers if answer.status_code == 201}
        self.check('simultaneous_retries', len(saved) == 1
                   and all(answer.status_code in (201, 409) for answer in answers)
                   and len(self.ids(self.a)) == len(race_ids) + 1 and self.total(self.a) - race_total == 4,
                   [answer.status_code for answer in answers])

        b_ids, b_total = self.ids(self.b), self.total(self.b)
        hidden = self.get(f'receipts/{rid}', self.b).status_code
        leaked = rid in b_ids or bool(self.stock(self.b, text))
        a_ids, a_total = self.ids(self.a), self.total(self.a)
        own = self.post(receipt(text, total='6.00'), self.b, key)
        own_id = own.json().get('id') if own.status_code == 201 else None
        self.check('families_isolated', hidden == 404 and not leaked and own_id and own_id != rid
                   and self.total(self.b) - b_total == 6
                   and self.ids(self.a) == a_ids and self.total(self.a) == a_total,
                   {'hidden': hidden, 'leaked': leaked, 'own': own.status_code})

        stock = self.stock(self.a, text)
        self.check('inventory_matches', stock == [Decimal(2)], [str(row) for row in stock])
        self.review(text)
        if self.invitation:
            good = self.client.post('/api/v1/access/exchange', json={'invitation': self.invitation})
            bad = self.client.post('/api/v1/access/exchange', json={'invitation': 'x' * 40})
            works = good.status_code == 200 and self.get(
                f'receipts/{rid}', {'Authorization': 'Bearer ' + good.json()['access_token']}).status_code == 200
            self.check('private_invitation', works and bad.status_code == 401, [good.status_code, bad.status_code])
        return self.results

    def doubts(self, who, text):
        found, offset = [], 0
        while True:
            page = self.get('product-reviews', who, limit=100, offset=offset)
            page.raise_for_status()
            items = page.json()['items']
            found += [row['id'] for row in items if row['text'].casefold() == text.casefold()]
            if len(items) < 100:
                return found
            offset += 100

    def review(self, text):
        mine, theirs = self.doubts(self.a, text), self.doubts(self.b, text)
        seen = {'mine': len(mine), 'theirs': len(theirs)}
        if len(mine) != 1:
            self.check('product_review', False, seen)
            return
        path = f'/api/v1/product-reviews/{mine[0]}/resolve'
        body = {'new_product': {'name': 'QA product ' + self.run, 'unit': 'unit'}}
        seen['other_family'] = self.client.post(path, json=body, headers=self.b).status_code
        seen['own_family'] = self.client.post(path, json=body, headers=self.a).status_code
        seen['left'] = len(self.doubts(self.a, text))
        seen['other_family_still_asked'] = len(self.doubts(self.b, text))
        self.check('product_review', seen == {'mine': 1, 'theirs': 1, 'other_family': 404, 'own_family': 200,
                                              'left': 0, 'other_family_still_asked': 1}, seen)


def decide(results, required):
    if set(results) - set(required):
        return 'INVALID_EVIDENCE'
    if any(not row['ok'] for row in results.values()):
        return 'FAIL'
    return 'PASS' if set(results) == set(required) else 'NO_EVIDENCE'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--base-url', required=True)
    parser.add_argument('--family-a', required=True)
    parser.add_argument('--family-b', required=True)
    parser.add_argument('--version', required=True, help='Version declared by the evaluated commit')
    parser.add_argument('--target', required=True, help='Evaluated product commit')
    parser.add_argument('--scope', required=True)
    parser.add_argument('--report', required=True)
    args = parser.parse_args()
    invitation = os.environ.get('QA_INVITATION') or None
    required = REQUIRED + (('private_invitation',) if invitation else ())
    report = {'scope': args.scope, 'target': args.target, 'decision': 'NO_EVIDENCE', 'checks': {}}
    try:
        secret = os.environ.get('QA_JWT_SECRET', '')
        if len(secret) < 32:
            raise SystemExit('QA_JWT_SECRET is missing: the gate cannot evaluate this environment')
        with httpx.Client(base_url=args.base_url, timeout=30, follow_redirects=False) as client:
            for _ in range(30):  # a sleeping or starting service may need a moment
                try:
                    if client.get('/health').status_code == 200:
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(2)
            journey = Journey(client, secret, args.family_a, args.family_b, args.version, invitation)
            report['checks'] = journey.results
            journey.execute()
            report['decision'] = decide(journey.results, required)
    except SystemExit as exc:
        report['error'] = str(exc)
    except Exception as exc:  # any surprise is missing evidence, never a pass
        report['error'] = type(exc).__name__
        if any(not row['ok'] for row in report['checks'].values()):
            report['decision'] = 'FAIL'
    with open(args.report, 'w') as out:
        json.dump(report, out, indent=2)
    print(json.dumps(report, indent=2))
    sys.exit(0 if report['decision'] == 'PASS' else 1)


if __name__ == '__main__':
    main()

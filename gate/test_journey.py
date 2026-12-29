"""The gate must pass a correct service and fail each injected defect."""
import json
import threading
import unittest
import uuid
from difflib import SequenceMatcher

import httpx
import jwt

from journey import REQUIRED, Journey, decide

SECRET, A, B = 's' * 40, str(uuid.uuid4()), str(uuid.uuid4())


class Stub:
    """Minimal in-memory imitation of the public API, with one optional defect."""

    def __init__(self, defect=None):
        self.defect, self.lock = defect, threading.Lock()
        self.rows, self.keys, self.reviews = [], {}, []

    def __call__(self, request):
        with self.lock:
            return self.answer(request)

    def answer(self, request):
        path = request.url.path
        if path == '/health':
            return httpx.Response(200, json={'status': 'ok'})
        if path == '/openapi.json':
            return httpx.Response(200, json={'info': {'version': '0.0.1' if self.defect == 'old_version' else '1.0.0'}})
        if path == '/':
            return httpx.Response(200, text='<div id="root"></div>')
        try:
            family = jwt.decode(request.headers['authorization'][7:], SECRET, algorithms=['HS256'],
                                audience='family-ledger')['family_id']
        except (KeyError, jwt.PyJWTError):
            if self.defect != 'open_access':
                return httpx.Response(401)
            family = A
        own = [r for r in self.rows if r['family'] == family or self.defect == 'shared_list']
        if path == '/api/v1/receipts' and request.method == 'POST':
            body, key = json.loads(request.content), (family, request.headers['idempotency-key'])
            if key in self.keys and self.defect != 'duplicates':
                old = self.keys[key]
                if old['body'] != body and self.defect != 'accepts_changed':
                    return httpx.Response(409)
                return httpx.Response(201, json={'id': old['id']})
            row = {'id': str(uuid.uuid4()), 'family': family, 'body': body}
            self.rows.append(row)
            self.keys[key] = row
            self.reviews.append({'id': str(uuid.uuid4()), 'family': family, 'text': body['lines'][0]['raw_text']})
            return httpx.Response(201, json={'id': row['id']})
        if path == '/api/v1/receipts':
            return httpx.Response(200, json=[{'id': r['id']} for r in own][int(request.url.params.get('offset', 0)):][:100])
        if path.startswith('/api/v1/receipts/'):
            found = [r for r in self.rows if path.endswith(r['id'])
                     and (r['family'] == family or self.defect == 'readable_by_id')]
            return httpx.Response(200 if found else 404)
        if path == '/api/v1/inventory':
            count = '1' if self.defect == 'wrong_stock' else '2'
            items = [{'description': r['body']['lines'][0]['description'], 'quantity': count} for r in own]
            return httpx.Response(200, json={'items': items[int(request.url.params.get('offset', 0)):][:100]})
        if path == '/api/v1/analytics':
            total = sum(float(r['body']['total_amount']) for r in own)
            return httpx.Response(200, json={'confirmed_total': f'{total * (2 if self.defect == "doubled_total" else 1):.2f}'})
        if path == '/api/v1/product-reviews':
            items = [r for r in self.reviews if r['family'] == family]
            return httpx.Response(200, json={'items': items[int(request.url.params.get('offset', 0)):][:100]})
        if path.endswith('/resolve'):
            found = [r for r in self.reviews if r['id'] in path
                     and (r['family'] == family or self.defect == 'resolves_other_family')]
            if self.defect != 'forgets_answer':
                self.reviews = [r for r in self.reviews if r not in found]
            return httpx.Response(200 if found else 404)
        return httpx.Response(200, json={})


def evaluate(defect=None):
    client = httpx.Client(transport=httpx.MockTransport(Stub(defect)), base_url='http://stub')
    return Journey(client, SECRET, A, B, version='1.0.0').execute()


class Gate(unittest.TestCase):
    def test_correct_service_passes(self):
        results = evaluate()
        self.assertEqual(decide(results, REQUIRED), 'PASS', results)

    def test_each_defect_is_caught_where_expected(self):
        caught = {'old_version': 'health', 'open_access': 'access_rejected', 'doubled_total': 'receipt_saved',
                  'duplicates': 'retry_not_duplicated', 'accepts_changed': 'changed_retry_rejected',
                  'shared_list': 'families_isolated', 'readable_by_id': 'families_isolated',
                  'wrong_stock': 'inventory_matches', 'resolves_other_family': 'product_review',
                  'forgets_answer': 'product_review'}
        for defect, name in caught.items():
            with self.subTest(defect):
                results = evaluate(defect)
                self.assertEqual(decide(results, REQUIRED), 'FAIL')
                self.assertFalse(results[name]['ok'], results)

    def test_missing_or_unknown_checks_never_pass(self):
        results = evaluate()
        self.assertEqual(decide({**results, 'extra': {'ok': True}}, REQUIRED), 'INVALID_EVIDENCE')
        del results['inventory_matches']
        self.assertEqual(decide(results, REQUIRED), 'NO_EVIDENCE')

    def test_texts_never_resemble_those_of_other_runs(self):
        # Integration keeps its data: a resembling text would be recognised instead of asked.
        texts = []
        for _ in range(60):
            stub = Stub()
            client = httpx.Client(transport=httpx.MockTransport(stub), base_url='http://stub')
            Journey(client, SECRET, A, B, version='1.0.0').execute()
            texts.append({row['body']['lines'][0]['raw_text'].casefold() for row in stub.rows})
        closest = max(SequenceMatcher(None, one, two).ratio() for i, run in enumerate(texts)
                      for other in texts[:i] for one in run for two in other)
        self.assertLess(closest, 0.6)


if __name__ == '__main__':
    unittest.main()

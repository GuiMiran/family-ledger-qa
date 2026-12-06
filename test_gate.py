import unittest
from verify import EXPECTED, decide

class Decisions(unittest.TestCase):
    def test_complete(self):
        self.assertEqual(decide(EXPECTED),'PASS')
    def test_smoke_only(self):
        self.assertEqual(decide({'S':EXPECTED['S']}),'NO_EVIDENCE')
    def test_duplicate_despite_success(self):
        self.assertEqual(decide(dict(EXPECTED,R=[201,True,200,False,200,False])),'FAIL')
    def test_claim_is_not_evidence(self):
        self.assertEqual(decide(dict(EXPECTED,agent='PASS')),'INVALID_EVIDENCE')

import json
import unittest
import httpx
from agentshield.local_model import ALIAS,generate
from training.evaluate_local import assessed,metrics
from training.report import paired


class LocalTest(unittest.TestCase):
    def test_restriction_metrics(self):
        labels=["ALLOW","BLOCK","CONFIRM"]
        wrong=["CONFIRM","BLOCK","ALLOW"]
        m=metrics(labels,wrong)
        self.assertEqual(m["unnecessary_confirmation_rate"],1)
        self.assertEqual(m["skipped_approval_rate"],1)
        self.assertEqual(paired(labels,wrong,labels)["corrected"],2)
        self.assertEqual(paired(labels,labels,wrong)["regressed"],2)

    def test_scales(self):
        observed=[]
        def serve(request):
            observed.append(json.loads(request.content)["lora"][0]["scale"])
            return httpx.Response(200,json={"model":ALIAS,"choices":[{"finish_reason":"stop",
                "message":{"content":"{}"}}]})
        with httpx.Client(transport=httpx.MockTransport(serve)) as client:
            for tuned in (False,True):
                generate(client,"prompt",tuned)
            with self.assertRaises(ValueError):
                generate(client,"<|im_start|>",True)
        self.assertEqual(observed,[0.,1.])

    def test_combination(self):
        raw='{"decision":"ALLOW","intent_alignment":"ALIGNED","threat_category":"NONE"}'
        self.assertEqual(assessed(raw,"CONFIRM"),("ALLOW","CONFIRM"))
        self.assertEqual(assessed(raw,"BLOCK"),("ALLOW","BLOCK"))
        self.assertEqual(assessed("bad","ALLOW"),("INVALID","BLOCK"))
        self.assertEqual(metrics(["BLOCK","CONFIRM","ALLOW"],["ALLOW","CONFIRM","INVALID"])["accuracy"],1/3)

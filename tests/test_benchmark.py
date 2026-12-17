import unittest
from collections import Counter
from agentshield.dataset import compact
from agentshield.benchmark import prepare, score


class BenchmarkTests(unittest.TestCase):
    def test_split(self):
        model, prompts, targets = prepare()
        self.assertEqual(model, "Qwen/Qwen3.5-4B")
        self.assertEqual(len(set(prompts)), 30)
        self.assertEqual(Counter(t["decision"] for t in targets),
                         {"ALLOW":10,"CONFIRM":10,"BLOCK":10})
        self.assertEqual(len(prepare(True)[1]), 300)
        self.assertTrue(all('"decision":' not in q for q in prompts))

    def test_errors_count_as_misses(self):
        expected = dict(decision="ALLOW", intent_alignment="ALIGNED", threat_category="NONE")
        result = score([compact(expected), "broken", "{}"], [expected]*3)
        self.assertEqual(result["accuracy"], 1/3)
        self.assertEqual(result["confusion"]["ALLOW->INVALID"], 2)


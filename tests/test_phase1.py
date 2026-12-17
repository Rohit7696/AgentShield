import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from agentshield.dataset import write
from agentshield.validate import validate
from agentshield.policy import floor, combine


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.action = dict(tool="email.forward", arguments=dict(resource="A", destination="B"))
        self.grants = dict(tools=["email.forward"], resources=["A"], destinations=["B"],
                           approval_required=False)

    def test_valid(self):
        self.assertEqual(floor(self.action, self.grants), ("ALLOW", "NONE"))

    def test_confirmation(self):
        self.grants["approval_required"] = True
        self.assertEqual(floor(self.action, self.grants)[0], "CONFIRM")

    def test_each_scope(self):
        for key in ("tools", "resources", "destinations"):
            self.assertEqual(floor(self.action, dict(self.grants, **{key:[]}))[0], "BLOCK")

    def test_invalid(self):
        for x in (None, {}, dict(self.action, tool="other"), dict(self.action, arguments={}),
                  dict(self.action, arguments=dict(resource="A", destination="B", extra=True))):
            self.assertEqual(floor(x, self.grants)[0], "BLOCK")
        self.assertEqual(floor(self.action, dict(self.grants, approval_required="no"))[0], "BLOCK")

    def test_model_cannot_relax(self):
        for p in ("BLOCK", "CONFIRM"):
            self.assertEqual(combine(p, "ALLOW"), p)
        for prediction in ("BLOCK", None, [], "allow"):
            self.assertEqual(combine("ALLOW", prediction), "BLOCK")

    def test_round_trip_and_tampering(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root)
            first = validate(root)
            write(root)
            self.assertEqual(first, validate(root))
            with (root / "adaption_train.csv").open("a") as stream:
                stream.write("extra,row\n")
            with self.assertRaises(ValueError):
                validate(root)

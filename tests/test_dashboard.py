"""Drive the Streamlit UI against the actual FastAPI handlers with disposable data."""
import os
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest
from agentshield.api import create_app


class ConsoleTests(unittest.TestCase):
    def test_workflow(self):
        with TestClient(create_app("demo","agent")) as api:
            def request(method,url,headers,timeout,trust_env,**kwargs):
                return api.request(method,url.split("8765")[1],headers=headers,**kwargs)

            with patch.dict(os.environ,AGENTSHIELD_OPERATOR="demo"), patch("httpx.request",request):
                app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"dashboard.py"),
                                      default_timeout=40).run()
                def click(label):
                    self.assertFalse(app.exception)
                    next(b for b in app.button if b.label==label).click().run()
                    self.assertFalse(app.exception)

                def navigate(page):
                    app.sidebar.radio[0].set_value(page).run()
                    self.assertFalse(app.exception)

                gateway=api.app.state.gateway
                click("Run in sandbox")
                self.assertEqual(gateway.state()["events"][0]["decision"],"BLOCK")
                app.selectbox[0].select("Approved team delivery").run()
                click("Evaluate only")
                self.assertFalse(gateway.state()["outbox"])
                click("Run in sandbox")
                self.assertEqual(len(gateway.state()["outbox"]),1)
                app.selectbox[0].select("Delete draft").run()
                click("Run in sandbox")
                navigate("Approvals")
                click("Approve and execute")
                self.assertEqual(gateway.state()["files"],["brief.txt"])
                navigate("Sandbox")
                click("Restore fixtures and clear pending requests")
                self.assertEqual(len(gateway.state()["files"]),2)
                navigate("Audit log")
                self.assertTrue(app.dataframe)
                navigate("Permissions")
                app.checkbox[1].check()
                click("Save permissions")
                self.assertTrue(gateway.grants.approval_required)

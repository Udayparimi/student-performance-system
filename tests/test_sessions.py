import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


def session():
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "student.py"), default_timeout=60).run()
    app.sidebar.radio[0].set_value("Database Management").run()
    assert not app.exception
    return app


def count(app):
    return len(app.dataframe[-1].value)


class StudentSessions(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ))
        os.environ.pop("STUDENT_DB_PATH", None)

    def test_add_is_private_and_csv_is_unchanged(self):
        a, b = session(), session()
        initial = count(a)
        a.button[0].click().run()
        self.assertEqual(count(a.run()), initial + 1)
        self.assertEqual(count(b.run()), initial)
        a.sidebar.radio[0].set_value("Data Analysis").run()
        self.assertEqual(int(a.metric[0].value), initial)

    def test_explicit_persistence(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        os.environ["STUDENT_DB_PATH"] = str(Path(folder) / "practice.db")
        a = session()
        initial = count(a)
        a.button[0].click().run()
        self.assertEqual(count(session()), initial + 1)

"""Tests the watcher with a fake Jenkins and a fake database."""
import datetime
import json
import sys
import unittest
from unittest import mock

# The logic can be tested without a database driver installed.
sys.modules.setdefault("psycopg", mock.MagicMock())

import watch  # noqa: E402

BUILDS = json.dumps({"builds": [
    {"number": 5, "result": None, "building": True},
    {"number": 4, "result": "FAILURE", "building": False},
    {"number": 3, "result": "SUCCESS", "building": False},
    {"number": 2, "result": "FAILURE", "building": False},
]})
STARTED = datetime.datetime(2026, 12, 29, tzinfo=datetime.timezone.utc)


class Watch(unittest.TestCase):
    def run_check(self, already_saved, log, email_error=None):
        with mock.patch("watch.get", return_value=BUILDS), \
             mock.patch("watch.get_build", side_effect=lambda *a: (a[-1], STARTED, log)), \
             mock.patch("watch.print", create=True), \
             mock.patch("watch.alert.is_configured", return_value=True), \
             mock.patch("watch.alert.send", side_effect=email_error) as send, \
             mock.patch("watch.database") as database:
            database.saved_builds.return_value = already_saved
            watch.check_once("url", "user", "token", "buildguard")
            saved = [call.args[1] for call in database.save.call_args_list]
            emailed = [call.args[1] for call in send.call_args_list]
            self.assertEqual(saved, emailed)  # one email for each new failure
            return saved

    def test_saves_every_new_failure(self):
        self.assertEqual(self.run_check(set(), "Finished: FAILURE"), [2, 4])

    def test_skips_builds_already_saved(self):
        self.assertEqual(self.run_check({2}, "Finished: FAILURE"), [4])

    def test_email_problem_does_not_stop_the_analyzer(self):
        self.assertEqual(self.run_check(set(), "Finished: FAILURE", OSError("offline")), [2, 4])

    def test_waits_until_the_log_is_complete(self):
        self.assertEqual(self.run_check(set(), "still being written"), [])


if __name__ == "__main__":
    unittest.main()

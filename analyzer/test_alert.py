"""Tests the email alert without sending a real email."""
import os
import unittest
from unittest import mock

import alert
from analyze import Result

SETTINGS = {"EMAIL_USER": "me@example.com", "EMAIL_PASSWORD": "abcd efgh",
            "EMAIL_TO": "", "JENKINS_PUBLIC_URL": "", "SMTP_HOST": "", "SMTP_PORT": ""}
RESULT = Result(True, "Compile", "dependency", "Check the package name.",
                ["E: Unable to locate package cmakee"])


class Alert(unittest.TestCase):
    def test_message(self):
        with mock.patch.dict(os.environ, SETTINGS):
            message = alert.build_message("buildguard", 7, RESULT)
        self.assertEqual(message["Subject"], "[BuildGuard] buildguard #7 failed: dependency")
        self.assertEqual(message["To"], "me@example.com")
        body = message.get_content()
        self.assertIn("E: Unable to locate package cmakee", body)
        self.assertIn("Check the package name.", body)
        self.assertIn("http://localhost:8082/job/buildguard/7/console", body)

    def test_encrypts_before_logging_in(self):
        with mock.patch.dict(os.environ, SETTINGS), mock.patch("alert.smtplib.SMTP") as smtp:
            alert.send("buildguard", 7, RESULT)
        smtp.assert_called_once_with("smtp.gmail.com", 587, timeout=30)
        server = smtp.return_value.__enter__.return_value
        self.assertEqual([call[0] for call in server.method_calls],
                         ["starttls", "login", "send_message"])
        server.login.assert_called_once_with("me@example.com", "abcdefgh")


if __name__ == "__main__":
    unittest.main()

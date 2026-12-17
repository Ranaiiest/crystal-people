import os
import sys
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from itsdangerous import URLSafeTimedSerializer
from pydantic import ValidationError

from people import auth, config
from people.schemas import Coaching, CoachingRequest, ReviewCreate, ReviewDraft
from people.users import EMPLOYEES, MANAGER

SECRET = "s" * 40


class ConfigTests(unittest.TestCase):
    def test_required_rejects_missing_and_placeholders(self):
        for bad in ("", "   ", "YOUR_KEY", "REPLACE_WITH_SECRET", "https://YOUR_PROJECT_REF.supabase.co"):
            with patch.dict(os.environ, {"TEST_VAR": bad}):
                with self.assertRaises(HTTPException) as ctx:
                    config.required("TEST_VAR")
                self.assertEqual(ctx.exception.status_code, 503)

    def test_required_strips_whitespace(self):
        with patch.dict(os.environ, {"TEST_VAR": "  valid-value  "}):
            self.assertEqual(config.required("TEST_VAR"), "valid-value")

    def test_provider_env_respects_vercel(self):
        with patch.dict(os.environ, {"VERCEL": "1", "LLM_PROVIDER": "ollama", "EMBEDDING_PROVIDER": "ollama"}):
            self.assertTrue(config.is_vercel())
            self.assertEqual(config.llm_provider(), "groq")
            self.assertEqual(config.embedding_provider(), "")

    def test_ollama_defaults(self):
        with patch.dict(os.environ, {"OLLAMA_MODEL": "", "OLLAMA_EMBEDDING_MODEL": "", "OLLAMA_BASE_URL": ""}):
            self.assertEqual(config.ollama_model(), "qwen2.5:7b")
            self.assertEqual(config.ollama_embedding_model(), "nomic-embed-text")
            self.assertEqual(config.ollama_base_url(), "http://localhost:11434")


class AuthTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {"DEMO_SESSION_SECRET": SECRET})
        env.start()
        self.addCleanup(env.stop)

    def test_short_secret_rejected(self):
        with patch.dict(os.environ, {"DEMO_SESSION_SECRET": "too-short"}):
            with self.assertRaises(HTTPException) as ctx:
                auth.serializer()
            self.assertEqual(ctx.exception.status_code, 503)

    def test_issue_and_verify_round_trip(self):
        token = auth.issue(MANAGER)
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
        self.assertEqual(auth.current_user(creds), MANAGER)

    def test_missing_or_tampered_or_unknown_user_token(self):
        with self.assertRaises(HTTPException) as ctx:
            auth.current_user(None)
        self.assertEqual(ctx.exception.status_code, 401)

        bad_creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="not-a-valid-token")
        with self.assertRaises(HTTPException) as ctx:
            auth.current_user(bad_creds)
        self.assertEqual(ctx.exception.status_code, 401)

        unknown_token = URLSafeTimedSerializer(SECRET, salt="crystal-people-demo-v1").dumps("emp-99")
        unknown_creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=unknown_token)
        with self.assertRaises(HTTPException) as ctx:
            auth.current_user(unknown_creds)
        self.assertEqual(ctx.exception.status_code, 401)

    def test_role_guards(self):
        self.assertEqual(auth.manager(MANAGER), MANAGER)
        self.assertEqual(auth.employee(EMPLOYEES[0]), EMPLOYEES[0])
        with self.assertRaises(HTTPException) as ctx:
            auth.manager(EMPLOYEES[0])
        self.assertEqual(ctx.exception.status_code, 403)
        with self.assertRaises(HTTPException) as ctx:
            auth.employee(MANAGER)
        self.assertEqual(ctx.exception.status_code, 403)


class SchemaTests(unittest.TestCase):
    def test_review_draft_strict_types_and_extra_forbid(self):
        draft = ReviewDraft(output_quality=4, attendance=5, teamwork=3, comment="  Clear work.  ")
        self.assertEqual(draft.comment, "Clear work.")

        for invalid in (
            {"output_quality": "4", "attendance": 5, "teamwork": 3, "comment": "ok"},
            {"output_quality": True, "attendance": 5, "teamwork": 3, "comment": "ok"},
            {"output_quality": 0, "attendance": 5, "teamwork": 3, "comment": "ok"},
            {"output_quality": 6, "attendance": 5, "teamwork": 3, "comment": "ok"},
            {"output_quality": 4, "attendance": 5, "teamwork": 3, "comment": "   "},
            {"output_quality": 4, "attendance": 5, "teamwork": 3, "comment": "x" * 2001},
            {"output_quality": 4, "attendance": 5, "teamwork": 3, "comment": "ok", "extra": 1},
        ):
            with self.assertRaises(ValidationError):
                ReviewDraft(**invalid)

    def test_review_create_month_and_employee_id(self):
        row = ReviewCreate(
            employee_id="emp-05",
            month=date(2025, 1, 1),
            output_quality=4,
            attendance=4,
            teamwork=5,
            comment="Solid month.",
        )
        self.assertEqual(row.month.day, 1)

        with self.assertRaises(ValidationError):
            ReviewCreate(
                employee_id="emp-05",
                month=date(2025, 1, 15),
                output_quality=4,
                attendance=4,
                teamwork=5,
                comment="Solid month.",
            )
        with self.assertRaises(ValidationError):
            ReviewCreate(
                employee_id="mgr-01",
                month=date(2025, 1, 1),
                output_quality=4,
                attendance=4,
                teamwork=5,
                comment="Solid month.",
            )

    def test_coaching_request_and_response(self):
        req = CoachingRequest(
            output_quality=3,
            attendance=4,
            teamwork=4,
            comment="Good progress.",
            provider="ollama",
            model="qwen2.5:7b",
        )
        self.assertEqual(req.provider, "ollama")
        with self.assertRaises(ValidationError):
            CoachingRequest(
                output_quality=3,
                attendance=4,
                teamwork=4,
                comment="Good progress.",
                provider="unknown",
            )
        with self.assertRaises(ValidationError):
            Coaching(
                focus="Gap",
                follow_up_question="Question?",
                suggested_comment="Rewrite.",
                unexpected="nope",
            )

import json
import math
import os
import sys
import unittest
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import httpx
from fastapi.testclient import TestClient

from main import app
from people import coaching, config, ollama
from people.schemas import ReviewDraft

DRAFT = {"output_quality": 4, "attendance": 5, "teamwork": 3, "comment": "Could share a handoff checklist."}
MONTH = datetime.now(UTC).date().replace(day=1).isoformat()


class FakeStreamResponse:
    def __init__(self, lines):
        self._lines = lines

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    def raise_for_status(self):
        return None

    async def aiter_lines(self):
        for line in self._lines:
            yield line


class ApiTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {"DEMO_SESSION_SECRET": "x" * 40})
        env.start()
        self.addCleanup(env.stop)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def auth(self, user_id):
        response = self.client.post("/v1/demo/login", json={"user_id": user_id})
        return {"Authorization": f"Bearer {response.json()['token']}"}

    def test_roster_and_role_boundaries(self):
        users = self.client.get("/v1/demo/users").json()
        self.assertEqual(sum(user["role"] == "employee" for user in users), 20)
        self.assertEqual(sum(user["role"] == "manager" for user in users), 1)
        self.assertEqual(self.client.get("/v1/reviews/me").status_code, 401)
        self.assertEqual(self.client.get("/v1/team", headers=self.auth("emp-01")).status_code, 403)
        self.assertEqual(self.client.get("/v1/team", headers=self.auth("mgr-01")).status_code, 200)
        self.assertEqual(self.client.post("/v1/coaching", headers=self.auth("emp-01"), json=DRAFT).status_code, 403)

    def test_manager_write_and_employee_scope(self):
        row = {**DRAFT, "employee_id": "emp-01", "month": MONTH}
        saved = {**row, "id": str(uuid4()), "manager_id": "mgr-01", "created_at": datetime.now(UTC).isoformat()}
        with patch("people.routes.store.insert", return_value=saved) as insert:
            response = self.client.post("/v1/reviews", headers=self.auth("mgr-01"), json=row)
            self.assertEqual(response.status_code, 201)
            self.assertEqual(response.json()["comment"], DRAFT["comment"])
            self.assertEqual(insert.await_args.args[1], "mgr-01")
        with patch("people.routes.store.timeline", return_value=[]) as timeline:
            response = self.client.get("/v1/reviews/me?employee_id=emp-01", headers=self.auth("emp-02"))
            self.assertEqual(response.json(), [])
            timeline.assert_awaited_once_with("emp-02")

    def test_validation(self):
        row = {**DRAFT, "employee_id": "emp-01", "month": MONTH}
        headers = self.auth("mgr-01")
        for fields in ({"attendance": 6}, {"month": "2024-06-02"}, {"comment": " "}, {"month": "9999-01-01"}):
            response = self.client.post("/v1/reviews", headers=headers, json={**row, **fields})
            self.assertEqual(response.status_code, 422)

    def test_database_unique_conflict(self):
        with patch.dict(os.environ, {"SUPABASE_URL": "https://example.com", "SUPABASE_SECRET_KEY": "sb_secret_fake"}):
            duplicate = httpx.Response(409, json={"code": "23505"})
            with patch("people.store.httpx.AsyncClient.request", return_value=duplicate):
                row = {**DRAFT, "employee_id": "emp-01", "month": MONTH}
                response = self.client.post("/v1/reviews", headers=self.auth("mgr-01"), json=row)
                self.assertEqual(response.status_code, 409)

    def test_providers_endpoint_online_and_offline(self):
        with patch.dict(os.environ, {"VERCEL": "", "LLM_PROVIDER": ""}):
            with patch("people.routes.ollama.discover", return_value=(True, ["qwen2.5:7b", "llama3.2:3b"])):
                data = self.client.get("/v1/providers").json()
                self.assertTrue(data["ollama_online"])
                self.assertEqual(data["ollama_models"], ["qwen2.5:7b", "llama3.2:3b"])
                self.assertEqual(data["default_provider"], "ollama")
            with patch("people.routes.ollama.discover", return_value=(False, [])):
                data = self.client.get("/v1/providers").json()
                self.assertFalse(data["ollama_online"])
                self.assertEqual(data["ollama_models"], [])
                self.assertEqual(data["default_provider"], "groq")

    def test_providers_never_probes_ollama_on_vercel(self):
        with patch.dict(os.environ, {"VERCEL": "1", "LLM_PROVIDER": "ollama"}):
            with patch("people.routes.ollama.discover") as discover:
                data = self.client.get("/v1/providers").json()
                discover.assert_not_called()
                self.assertFalse(data["ollama_online"])
                self.assertEqual(data["ollama_models"], [])
                self.assertEqual(data["default_provider"], "groq")
            response = self.client.post(
                "/v1/coaching",
                headers=self.auth("mgr-01"),
                json={**DRAFT, "provider": "ollama", "model": "qwen2.5:7b"},
            )
            self.assertEqual(response.status_code, 503)


class CoachingTests(unittest.IsolatedAsyncioTestCase):
    async def test_fallback_and_input_minimization(self):
        result = {
            "focus": "The handoff gap is not described.",
            "follow_up_question": "What would make a handoff complete?",
            "suggested_comment": "Try using a checklist for your next handoff.",
        }
        replies = [
            httpx.Response(429, request=httpx.Request("POST", "https://api.groq.com")),
            httpx.Response(200, request=httpx.Request("POST", "https://api.groq.com"),
                           json={"choices": [{"message": {"content": json.dumps(result)}}]}),
        ]
        with patch.dict(os.environ, {"GROQ_API_KEY": "gsk_fake", "LLM_PROVIDER": "groq", "VERCEL": ""}):
            with patch("people.coaching.httpx.AsyncClient.post", side_effect=replies) as post:
                reply = await coaching.suggest(ReviewDraft(**DRAFT), provider="groq")
        self.assertEqual(reply.model_dump(), result)
        calls = [call.kwargs["json"] for call in post.await_args_list]
        self.assertEqual([call["model"] for call in calls], list(coaching.MODELS))
        self.assertEqual(json.loads(calls[0]["messages"][1]["content"]), DRAFT)


class OllamaTests(unittest.IsolatedAsyncioTestCase):
    def test_base_url_strips_trailing_slash_and_v1(self):
        with patch.dict(os.environ, {"OLLAMA_BASE_URL": "http://localhost:11434/v1/"}):
            self.assertEqual(config.ollama_base_url(), "http://localhost:11434")
        with patch.dict(os.environ, {"OLLAMA_BASE_URL": "http://localhost:11434///"}):
            self.assertEqual(config.ollama_base_url(), "http://localhost:11434")

    async def test_tags_offline_fallback(self):
        with patch.dict(os.environ, {"VERCEL": "", "OLLAMA_BASE_URL": "http://localhost:11434"}):
            with patch("people.ollama.httpx.AsyncClient.get", side_effect=httpx.ConnectError("offline")):
                online, models = await ollama.discover()
        self.assertEqual((online, models), (False, []))

    async def test_sync_chat_uses_native_endpoint_num_ctx_and_json_format(self):
        payload = {
            "model": "qwen2.5:7b",
            "message": {"content": json.dumps({
                "focus": "Missing example.",
                "follow_up_question": "Which handoff was delayed?",
                "suggested_comment": "Add a checklist to future handoffs.",
            })},
            "prompt_eval_count": 120,
            "eval_count": 48,
        }
        mock_response = httpx.Response(200, request=httpx.Request("POST", "http://localhost:11434/api/chat"), json=payload)
        with patch.dict(os.environ, {"VERCEL": "", "OLLAMA_BASE_URL": "http://localhost:11434/v1/"}):
            with patch("people.ollama.httpx.AsyncClient.post", return_value=mock_response) as post:
                result = await ollama.chat(
                    [{"role": "user", "content": "hi"}],
                    model="qwen2.5:7b",
                    temperature=0.3,
                    num_predict=512,
                    json_mode=True,
                )
        called_url = post.await_args.args[0]
        sent_json = post.await_args.kwargs["json"]
        self.assertEqual(called_url, "http://localhost:11434/api/chat")
        self.assertNotIn("/v1/chat/completions", called_url)
        self.assertFalse(sent_json["stream"])
        self.assertEqual(sent_json["options"]["num_ctx"], 16384)
        self.assertEqual(sent_json["options"]["temperature"], 0.3)
        self.assertEqual(sent_json["options"]["num_predict"], 512)
        self.assertEqual(sent_json["format"], "json")
        self.assertEqual(result["prompt_eval_count"], 120)
        self.assertEqual(result["eval_count"], 48)
        self.assertEqual(json.loads(result["content"])["focus"], "Missing example.")

    async def test_stream_chat_parses_ndjson_to_sse(self):
        ndjson_lines = [
            json.dumps({"message": {"content": "Hello"}, "done": False}),
            json.dumps({"message": {"content": " world"}, "done": False}),
            json.dumps({"message": {"content": ""}, "done": True}),
            json.dumps({"message": {"content": "ignored"}, "done": False}),
        ]
        captured = {}

        def fake_stream(method, url, json=None):
            captured["method"] = method
            captured["url"] = url
            captured["json"] = json
            return FakeStreamResponse(ndjson_lines)

        with patch.dict(os.environ, {"VERCEL": "", "OLLAMA_BASE_URL": "http://localhost:11434"}):
            with patch("people.ollama.httpx.AsyncClient.stream", side_effect=fake_stream):
                events = [chunk async for chunk in ollama.stream_chat([{"role": "user", "content": "hi"}], model="qwen2.5:7b")]
        self.assertEqual(captured["method"], "POST")
        self.assertEqual(captured["url"], "http://localhost:11434/api/chat")
        self.assertTrue(captured["json"]["stream"])
        self.assertEqual(captured["json"]["options"]["num_ctx"], 16384)
        self.assertEqual(events, [
            'data: {"type": "token", "text": "Hello"}\n\n',
            'data: {"type": "token", "text": " world"}\n\n',
            'data: {"type": "done"}\n\n',
        ])

    async def test_embeddings_l2_normalized(self):
        mock_response = httpx.Response(
            200,
            request=httpx.Request("POST", "http://localhost:11434/api/embeddings"),
            json={"embedding": [3.0, 4.0]},
        )
        with patch.dict(os.environ, {"VERCEL": "", "EMBEDDING_PROVIDER": "ollama", "OLLAMA_BASE_URL": "http://localhost:11434"}):
            with patch("people.ollama.httpx.AsyncClient.post", return_value=mock_response) as post:
                vec = await ollama.embed("check-in draft")
        self.assertEqual(post.await_args.args[0], "http://localhost:11434/api/embeddings")
        self.assertEqual(post.await_args.kwargs["json"], {"model": "nomic-embed-text", "prompt": "check-in draft"})
        self.assertAlmostEqual(vec[0], 0.6)
        self.assertAlmostEqual(vec[1], 0.8)
        self.assertAlmostEqual(math.sqrt(sum(v * v for v in vec)), 1.0)

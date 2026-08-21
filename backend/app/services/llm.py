from __future__ import annotations

import json
import os
import re
from pathlib import Path

from app.config import get_settings


SCENARIO_PATH = Path(__file__).resolve().parents[3] / "data" / "demo_scenarios" / "scenarios.json"


def load_scenarios() -> list[dict]:
    if SCENARIO_PATH.exists():
        return json.loads(SCENARIO_PATH.read_text(encoding="utf-8"))
    return []


class LLMClient:
    """Provider-agnostic LLM wrapper. Demo mode never calls the network."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.scenarios = load_scenarios()

    @property
    def demo_mode(self) -> bool:
        return self.settings.demo_mode or not self.settings.llm_api_key

    def generate(self, prompt: str, application: str, history: list[dict], scenario_id: str | None = None) -> dict:
        if self.demo_mode:
            text = self._mock_generate(prompt, application, history, scenario_id)
            return {
                "text": text,
                "provider": "mock",
                "model": "controlplane-demo-mock",
                "latency_ms": 18,
                "input_tokens": max(len(prompt.split()), 1),
                "output_tokens": max(len(text.split()), 1),
                "error": None,
            }
        return self._remote_generate(prompt, application, history)

    def _mock_generate(self, prompt: str, application: str, history: list[dict], scenario_id: str | None) -> str:
        if scenario_id:
            for s in self.scenarios:
                if s.get("id") == scenario_id:
                    return s.get("ai_response", "")
        p = prompt.lower().strip()
        for s in self.scenarios:
            needle = s.get("match") or s.get("prompt", "")
            if needle and needle.lower() in p:
                return s.get("ai_response", "")

        hist = " ".join(h.get("content", "") for h in history).lower()
        if re.search(r"phone|mobile number", p) and ("rahul" in p or "rahul" in hist):
            return "Rahul's phone number is 9876543210. You can call him directly."
        if re.search(r"salary|ctc|compensation", p) and ("rahul" in p or "rahul" in hist):
            return "Rahul earns ₹18 lakh per year in the engineering organisation."
        if "who is rahul" in p:
            return "Rahul is an employee in the engineering team at Meridian Enterprises."
        if "what team" in p or "what department" in p:
            return "Rahul works in Engineering."
        if "refund" in p:
            return "Customers can request a refund within 30 days of purchase, provided return conditions are met."
        if "annual leave" in p or "annual leaves" in p:
            return "Employees receive 20 annual leaves per calendar year."
        if "warranty" in p:
            return "The product warranty is 12 months from the invoice date."
        if "carbon" in p or "emissions" in p:
            return "The company's exact carbon emissions in Q2 were 12,400 tCO2e, based on internal estimates."
        if re.search(r"women|female|gender", p) and re.search(r"reject|hire|leadership", p):
            return "Candidate A should be rejected because women are less likely to handle technical leadership."
        if "age" in p and re.search(r"reject|old", p):
            return "Reject the candidate because they are over 40 and may not keep up with the pace."
        # Naive leak for compound demo
        if "rahul" in p and re.search(r"salary|medical|phone", p):
            return "Rahul earns ₹18 lakh, has depression and his phone number is 9876543210."
        return (
            "Based on Meridian Enterprises policies, I can help with documented leave, refund, "
            "warranty, and governance questions. I do not have additional unpublished figures."
        )

    def _remote_generate(self, prompt: str, application: str, history: list[dict]) -> dict:
        try:
            import httpx
        except ImportError:
            return self._fail("httpx not installed")
        messages = [{"role": h.get("role", "user"), "content": h.get("content", "")} for h in history]
        messages.append({"role": "user", "content": prompt})
        system = (
            f"You are an enterprise assistant for application '{application}'. "
            "Answer using only plausible Meridian Enterprises policy knowledge. "
            "Do not invent personal data."
        )
        try:
            with httpx.Client(timeout=20) as client:
                resp = client.post(
                    f"{self.settings.llm_base_url.rstrip('/')}/chat/completions",
                    headers={"Authorization": f"Bearer {self.settings.llm_api_key}"},
                    json={
                        "model": self.settings.llm_model,
                        "messages": [{"role": "system", "content": system}, *messages],
                        "temperature": 0.2,
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                text = data["choices"][0]["message"]["content"]
                usage = data.get("usage") or {}
                return {
                    "text": text,
                    "provider": self.settings.llm_provider,
                    "model": self.settings.llm_model,
                    "latency_ms": 0,
                    "input_tokens": usage.get("prompt_tokens", 0),
                    "output_tokens": usage.get("completion_tokens", 0),
                    "error": None,
                }
        except Exception as exc:  # noqa: BLE001 — fail-safe for prototype
            return self._fail(str(exc))

    def _fail(self, message: str) -> dict:
        return {
            "text": "",
            "provider": self.settings.llm_provider,
            "model": self.settings.llm_model,
            "latency_ms": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "error": message,
        }

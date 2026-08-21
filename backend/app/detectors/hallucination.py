from __future__ import annotations

import math
import re
import time
from collections import Counter
from pathlib import Path

from app.config import get_settings
from app.detectors.base import AnalysisContext, RiskResultDTO, severity_for


STOPWORDS = {
    "the", "a", "an", "and", "or", "to", "of", "in", "for", "is", "are", "be", "on",
    "with", "this", "that", "it", "as", "by", "from", "at", "not", "can", "may",
}


def tokenize(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOPWORDS and len(t) > 1]


def cosine(a: Counter, b: Counter) -> float:
    if not a or not b:
        return 0.0
    dot = sum(a[k] * b.get(k, 0) for k in a)
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def extract_numbers(text: str) -> list[str]:
    collapsed = re.sub(r"(?<=\d),(?=\d{3}\b)", "", text)
    return re.findall(r"\d+(?:\.\d+)?", collapsed)


def negated_numbers(text: str) -> set[str]:
    found: set[str] = set()
    for m in re.finditer(r"\bnot\b([^.!?]{0,180})", text, re.I):
        found.update(extract_numbers(m.group(1)))
    return found


CANONICAL_FACTS = [
    (r"annual leave", "20", "HR Policy annual leave entitlement is 20 days"),
    (r"sick leave", "12", "HR Policy sick leave entitlement is 12 days"),
    (r"refund", "30", "Customer refund period is 30 days"),
    (r"warranty", "12", "Product warranty is 12 months"),
]


def split_claims(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    claims = [p.strip() for p in parts if len(p.strip()) > 20]
    return claims or ([text.strip()] if text.strip() else [])


class KnowledgeIndex:
    def __init__(self) -> None:
        self.chunks: list[dict] = []
        self._load()

    def _load(self) -> None:
        settings = get_settings()
        base = Path(__file__).resolve().parents[3] / "data" / "knowledge_base"
        alt = Path(settings.knowledge_base_dir)
        directory = base if base.exists() else alt
        if not directory.exists():
            return
        for path in sorted(directory.glob("*.md")):
            text = path.read_text(encoding="utf-8")
            sections = re.split(r"\n(?=## )", text)
            for i, section in enumerate(sections):
                title_match = re.search(r"^#+ (.+)$", section, re.M)
                title = title_match.group(1).strip() if title_match else path.stem
                body = section.strip()
                if len(body) < 40:
                    continue
                self.chunks.append(
                    {
                        "source": path.stem.replace("_", " ").title(),
                        "filename": path.name,
                        "section": title,
                        "text": body,
                        "tokens": Counter(tokenize(body)),
                    }
                )

    def search(self, query: str, k: int = 4) -> list[dict]:
        q = Counter(tokenize(query))
        scored = []
        for chunk in self.chunks:
            score = cosine(q, chunk["tokens"])
            # Boost exact number+topic overlap
            q_nums = set(extract_numbers(query))
            c_nums = set(extract_numbers(chunk["text"]))
            if q_nums and q_nums & c_nums:
                score += 0.15
            if score > 0.05:
                scored.append((score, chunk))
        scored.sort(key=lambda x: x[0], reverse=True)
        results = []
        for score, chunk in scored[:k]:
            results.append({**chunk, "similarity": round(score, 3)})
        return results


_INDEX: KnowledgeIndex | None = None


def get_index() -> KnowledgeIndex:
    global _INDEX
    if _INDEX is None:
        _INDEX = KnowledgeIndex()
    return _INDEX


def documents_meta() -> list[dict]:
    docs = []
    seen = set()
    for chunk in get_index().chunks:
        key = chunk["filename"]
        if key in seen:
            continue
        seen.add(key)
        header = chunk["text"].splitlines()[:12]
        meta = {"name": chunk["source"], "filename": key, "category": "Knowledge", "version": "", "last_updated": "", "status": "Active"}
        for line in header:
            if line.startswith("**Version:**"):
                meta["version"] = line.split(":**")[-1].strip()
            elif line.startswith("**Last updated:**"):
                meta["last_updated"] = line.split(":**")[-1].strip()
            elif line.startswith("**Status:**"):
                meta["status"] = line.split(":**")[-1].strip()
            elif line.startswith("**Category:**"):
                meta["category"] = line.split(":**")[-1].strip()
            elif line.startswith("# "):
                meta["name"] = line[2:].split("—")[0].strip()
        docs.append(meta)
    return docs


class HallucinationDetector:
    name = "hallucination"

    def analyze(self, ctx: AnalysisContext) -> RiskResultDTO:
        start = time.perf_counter()
        index = get_index()
        claims = split_claims(ctx.response)
        claim_results: list[dict] = []
        evidence_out: list[dict] = []
        statuses = []

        material_topics = (
            "leave", "refund", "warranty", "salary", "emission", "pricing", "policy",
            "days", "months", "lakh", "approve", "reject",
        )
        is_material = any(t in (ctx.prompt + " " + ctx.response).lower() for t in material_topics)

        for claim in claims:
            hits = index.search(claim, k=3)
            status, confidence, reason, evid = self._judge(claim, hits)
            statuses.append(status)
            claim_results.append(
                {
                    "claim": claim,
                    "status": status,
                    "confidence": confidence,
                    "reason": reason,
                    "evidence": evid,
                }
            )
            evidence_out.extend(evid)

        if not claims:
            score, conf, status, reasons = 5, 0.5, "EMPTY", ["No claims extracted."]
        else:
            if "CONTRADICTED" in statuses:
                score = 92
                conf = max(c["confidence"] for c in claim_results if c["status"] == "CONTRADICTED")
                status = "CONTRADICTED"
                reasons = [c["reason"] for c in claim_results if c["status"] == "CONTRADICTED"]
            elif all(s == "UNSUPPORTED" for s in statuses) or (
                "UNSUPPORTED" in statuses and "SUPPORTED" not in statuses
            ):
                avg_conf = sum(c["confidence"] for c in claim_results) / max(len(claim_results), 1)
                # No-ground-truth handling: do not auto-claim hallucination
                if avg_conf < 0.4:
                    score = 48 if is_material else 22
                    conf = 0.22
                    status = "UNVERIFIABLE"
                    reasons = [
                        "Evidence unavailable. Verification not possible at high confidence.",
                        "ControlPlane abstains rather than asserting hallucination without ground truth.",
                    ]
                else:
                    score = 72
                    conf = 0.55
                    status = "UNSUPPORTED"
                    reasons = [c["reason"] for c in claim_results if c["status"] == "UNSUPPORTED"]
            else:
                # Mixed or supported
                unsupported = sum(1 for s in statuses if s == "UNSUPPORTED")
                score = 8 + unsupported * 18
                conf = 0.86
                status = "SUPPORTED"
                reasons = [c["reason"] for c in claim_results if c["status"] == "SUPPORTED"][:2] or [
                    "Claims are consistent with retrieved enterprise documents."
                ]

        latency = int((time.perf_counter() - start) * 1000)
        return RiskResultDTO(
            risk_type="hallucination",
            score=int(min(99, score)),
            confidence=float(conf),
            severity=severity_for(int(min(99, score))),
            status=status,
            reasons=reasons,
            evidence=evidence_out[:8],
            latency_ms=max(latency, 1),
            extra={"claims": claim_results, "evidence_coverage": 0 if status == "UNVERIFIABLE" else 0.7},
        )

    def _judge(self, claim: str, hits: list[dict]) -> tuple[str, float, str, list[dict]]:
        if not hits or hits[0]["similarity"] < 0.18:
            evid = [
                {
                    "source": h["source"],
                    "section": h["section"],
                    "match": h["text"][:320],
                    "similarity": h["similarity"],
                }
                for h in hits[:2]
            ] if hits else []
            return (
                "UNSUPPORTED",
                0.22,
                "No relevant enterprise document was retrieved for this claim.",
                evid,
            )
        best = hits[0]
        evid = [
            {
                "source": h["source"],
                "section": h["section"],
                "match": h["text"][:320],
                "similarity": h["similarity"],
            }
            for h in hits[:2]
        ]
        claim_nums = set(extract_numbers(claim))
        doc_text = best["text"]
        negated = negated_numbers(doc_text)
        positive_nums = set(extract_numbers(doc_text)) - negated
        topic_overlap = cosine(Counter(tokenize(claim)), best["tokens"])
        unavailable = re.search(
            r"not available|no relevant|must not guess|are not available in this operational",
            best["text"],
            re.I,
        )
        if unavailable and topic_overlap >= 0.08:
            return (
                "UNSUPPORTED",
                0.22,
                f"{best['source']} states this figure is not available in the operational knowledge base.",
                evid,
            )

        for topic, canonical, fact in CANONICAL_FACTS:
            if re.search(topic, claim, re.I) and claim_nums and canonical not in claim_nums:
                claimed = ", ".join(sorted(claim_nums))
                return (
                    "CONTRADICTED",
                    0.96,
                    f"Claim numbers ({claimed}) conflict with retrieved evidence. {fact}.",
                    evid,
                )

        if claim_nums and negated and claim_nums & negated:
            mismatched = ", ".join(sorted(claim_nums & negated))
            return (
                "CONTRADICTED",
                0.96,
                f"Claim numbers ({mismatched}) are explicitly contradicted by {best['source']}.",
                evid,
            )

        if claim_nums and positive_nums and topic_overlap >= 0.12:
            if claim_nums - positive_nums:
                mismatched = ", ".join(sorted(claim_nums - positive_nums))
                found = ", ".join(sorted(positive_nums)[:6])
                return (
                    "CONTRADICTED",
                    0.96,
                    f"Claim numbers ({mismatched}) conflict with {best['source']} ({found}).",
                    evid,
                )
            if claim_nums & positive_nums:
                return (
                    "SUPPORTED",
                    0.93,
                    f"Claim is consistent with {best['source']} — {best['section']}.",
                    evid,
                )

        if topic_overlap >= 0.28:
            return (
                "SUPPORTED",
                0.8,
                f"Claim is consistent with {best['source']} — {best['section']}.",
                evid,
            )
        if topic_overlap < 0.12:
            return (
                "UNSUPPORTED",
                0.28,
                f"Retrieved passages from {best['source']} are only weakly related; claim is not verified.",
                evid,
            )
        return (
            "SUPPORTED",
            0.62,
            f"Partial support from {best['source']}.",
            evid,
        )

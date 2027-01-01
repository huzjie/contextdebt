"""哈希链账本。

每条记录的 entry_hash 覆盖「本条全部关键字段 + 上一条的 entry_hash」，
所以：改字段 / 删条目 / 断链 / 换顺序，全部能被 verify() 抓出来。

边界（写进 ADR）：改「首条」只断锚点不破后续 —— GENESIS 是外置常量，
整链可信的前提是锚点本身可信。这不是缺陷，是哈希链的固有限制，
必须写进文档而不是假装不存在。
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Tuple

from ..contract.canonical import digest_parts
from ..contract.errors import LoomError

GENESIS = "0" * 64


@dataclass(frozen=True)
class Entry:
    seq: int
    ts: float
    kind: str
    subject: str
    digest: str
    verdict: str
    tokens: int
    prev_hash: str
    entry_hash: str
    extra: Optional[Dict[str, Any]] = None

    def as_dict(self) -> dict:
        d = {
            "seq": self.seq,
            "ts": self.ts,
            "kind": self.kind,
            "subject": self.subject,
            "digest": self.digest,
            "verdict": self.verdict,
            "tokens": self.tokens,
            "prev_hash": self.prev_hash,
            "entry_hash": self.entry_hash,
        }
        if self.extra:
            d["extra"] = self.extra
        return d


def compute_hash(seq: int, ts: float, kind: str, subject: str, digest: str,
                 verdict: str, tokens: int, prev_hash: str) -> str:
    return digest_parts(
        str(seq),
        "%.6f" % ts,
        kind,
        subject,
        digest,
        verdict,
        str(tokens),
        prev_hash,
    )


class Ledger:
    def __init__(self, path: Optional[str] = None) -> None:
        self.path = path
        self.entries: List[Entry] = []
        if path and os.path.isfile(path):
            self._load()

    # ---- 写入 ----

    def extend(self, kind: str, subject: str, digest: str = "",
               verdict: str = "allow", tokens: int = 0,
               extra: Optional[Dict[str, Any]] = None,
               ts: Optional[float] = None) -> Entry:
        seq = len(self.entries)
        prev = self.entries[-1].entry_hash if self.entries else GENESIS
        t = time.time() if ts is None else ts
        h = compute_hash(seq, t, kind, subject, digest, verdict, tokens, prev)
        e = Entry(seq, t, kind, subject, digest, verdict, tokens, prev, h, extra)
        self.entries.append(e)
        self._persist()
        return e

    # ---- 校验 ----

    def verify(self) -> Tuple[bool, List[Dict[str, Any]]]:
        problems: List[Dict[str, Any]] = []
        prev = GENESIS
        for i, e in enumerate(self.entries):
            if e.seq != i:
                problems.append({"seq": e.seq, "why": "seq 不等于下标"})
            if e.prev_hash != prev:
                problems.append({"seq": e.seq, "why": "prev_hash 与上一条不衔接"})
            expect = compute_hash(e.seq, e.ts, e.kind, e.subject, e.digest,
                                  e.verdict, e.tokens, e.prev_hash)
            if expect != e.entry_hash:
                problems.append({"seq": e.seq, "why": "entry_hash 被改动"})
            prev = e.entry_hash
        # 锚点检查：首条 prev_hash 必须是 GENESIS
        if self.entries and self.entries[0].prev_hash != GENESIS:
            problems.append({"seq": 0, "why": "锚点不是 GENESIS"})
        return (not problems), problems

    def verify_anchored(self, anchors: Iterable[Dict[str, Any]]) -> Tuple[bool, List[Dict[str, Any]]]:
        """用外部锚点（{"seq": n, "entry_hash": "..."}）校验本链。

        每个锚点要求「该 seq 处的 entry_hash 与此处记录一致」。
        锚点由另一条链上的 anchor 条目提供 —— 改本链首条不会让锚点失效，
        但锚点会暴露出被改过的事实。
        """
        problems: List[Dict[str, Any]] = []
        _ok, base = self.verify()
        problems.extend(base)
        by_seq = {e.seq: e for e in self.entries}
        for a in anchors or []:
            seq = int(a.get("seq", -1))
            want = str(a.get("entry_hash", ""))
            got = by_seq.get(seq)
            if got is None:
                problems.append({"seq": seq, "why": "锚点引用的条目不存在"})
            elif got.entry_hash != want:
                problems.append({"seq": seq, "why": "条目哈希与外部锚点不一致"})
        return (not problems), problems

    def anchor_payload(self, seq: Optional[int] = None) -> Dict[str, Any]:
        """产出一个可放进另一条链的锚点载荷。"""
        if not self.entries:
            return {"seq": -1, "entry_hash": GENESIS}
        i = len(self.entries) - 1 if seq is None else max(0, min(seq, len(self.entries) - 1))
        return {"seq": i, "entry_hash": self.entries[i].entry_hash}

    def chain_status(self) -> Dict[str, Any]:
        ok, problems = self.verify()
        return {
            "ok": ok,
            "count": len(self.entries),
            "head": self.entries[-1].entry_hash if self.entries else GENESIS,
            "tail": self.entries[0].entry_hash if self.entries else GENESIS,
            "problems": problems,
        }

    # ---- 落盘 ----

    def to_jsonl(self) -> str:
        return "\n".join(json.dumps(e.as_dict(), ensure_ascii=False, sort_keys=True)
                         for e in self.entries) + ("\n" if self.entries else "")

    def _persist(self) -> None:
        if not self.path:
            return
        tmp = self.path + ".tmp"
        d = os.path.dirname(self.path)
        if d:
            os.makedirs(d, exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(self.to_jsonl())
        os.replace(tmp, self.path)

    def _load(self) -> None:
        self.entries = load_entries(self.path)


def load_entries(path: str) -> List[Entry]:
    if not path or not os.path.isfile(path):
        return []
    out: List[Entry] = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except json.JSONDecodeError as exc:
                raise LoomError("账本行不是合法 JSON: %s" % exc)
            out.append(Entry(
                seq=int(d.get("seq", 0)),
                ts=float(d.get("ts", 0.0)),
                kind=str(d.get("kind", "")),
                subject=str(d.get("subject", "")),
                digest=str(d.get("digest", "")),
                verdict=str(d.get("verdict", "")),
                tokens=int(d.get("tokens", 0)),
                prev_hash=str(d.get("prev_hash", "")),
                entry_hash=str(d.get("entry_hash", "")),
                extra=d.get("extra"),
            ))
    return out


def sum_tokens(entries: Iterable[Entry]) -> int:
    return sum(e.tokens for e in entries)


def by_kind(entries: Iterable[Entry]) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for e in entries:
        out[e.kind] = out.get(e.kind, 0) + 1
    return out


def by_verdict(entries: Iterable[Entry]) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for e in entries:
        out[e.verdict] = out.get(e.verdict, 0) + 1
    return out

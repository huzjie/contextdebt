"""回执渲染（JSON）。"""

from __future__ import annotations

import json
from typing import Any

from ..replay.engine import RunReport
from ..ledger import Ledger


def render(rep: RunReport, *, ledger: "Ledger | None" = None) -> str:
    payload: dict[str, Any] = rep.as_dict()
    if ledger is not None:
        payload["ledger"] = ledger.chain_status()
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True)

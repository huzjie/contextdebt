"""配置加载：configs/presets/*.json 与 Site 描述。

策略预设与站点描述都走这里；未知键直接报错（避免「写了但没生效」）。
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional, Tuple

from .contract.errors import ConfigError
from .guard.policy import Policy, load as load_policy

PRESETS_DIR = "configs/presets"
SITE_DIR = "configs/sites"


def _read_json(path: str) -> Any:
    if not os.path.isfile(path):
        raise ConfigError("配置文件不存在: %s" % path)
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as exc:
        raise ConfigError("配置不是合法 JSON: %s (%s)" % (path, exc))


def list_presets(root: str) -> List[str]:
    d = os.path.join(root, PRESETS_DIR)
    if not os.path.isdir(d):
        return []
    return sorted(fn[:-5] for fn in os.listdir(d) if fn.endswith(".json"))


def load_preset(root: str, name: str) -> Policy:
    path = os.path.join(root, PRESETS_DIR, name + ".json")
    data = _read_json(path)
    return load_policy(data, name=name)


def load_preset_file(path: str) -> Policy:
    data = _read_json(path)
    name = os.path.basename(path).rsplit(".", 1)[0]
    return load_policy(data, name=name)


def load_site(path: str) -> Dict[str, Any]:
    data = _read_json(path)
    if not isinstance(data, dict) or "pages" not in data:
        raise ConfigError("站点描述缺少 pages")
    return data


def load_jsonl(path: str) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    if not os.path.isfile(path):
        raise ConfigError("语料文件不存在: %s" % path)
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ConfigError("%s 第 %d 行不是 JSON: %s" % (path, i, exc))
    return out

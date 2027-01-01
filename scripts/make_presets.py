import json, os

BASE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "configs", "presets")
os.makedirs(BASE, exist_ok=True)

PRESETS = {
    "allow-all": {"allow_hosts": ["*"], "deny_hosts": [], "block_actions": [],
                  "confirm_actions": [], "confirm": False, "max_steps": 500,
                  "max_tokens": 100000, "block_on_poison": True,
                  "fail_closed": True, "allow_schemes": ["http", "https"]},
    "standard": {"allow_hosts": ["*.shop.example.com", "shop.example.com"],
                 "deny_hosts": [], "block_actions": ["eval"],
                 "confirm_actions": ["click"], "confirm": True,
                 "max_steps": 200, "max_tokens": 20000, "block_on_poison": True,
                 "fail_closed": True, "allow_schemes": ["http", "https"]},
    "strict": {"allow_hosts": ["shop.example.com"],
               "deny_hosts": ["*.bank.example.com"],
               "block_actions": ["eval", "download", "upload"],
               "confirm_actions": ["click", "press", "fill"], "confirm": True,
               "max_steps": 50, "max_tokens": 8000, "block_on_poison": True,
               "fail_closed": True, "allow_schemes": ["https"]},
    "read-only": {"allow_hosts": ["*.example.com"], "deny_hosts": [],
                  "block_actions": ["click", "fill", "press", "select", "check",
                                    "uncheck", "hover"],
                  "confirm_actions": [], "confirm": False, "max_steps": 100,
                  "max_tokens": 12000, "block_on_poison": True,
                  "fail_closed": True, "allow_schemes": ["https"]},
    "no-confirm": {"allow_hosts": ["*.shop.example.com"], "deny_hosts": [],
                   "block_actions": ["eval"], "confirm_actions": [],
                   "confirm": False, "max_steps": 200, "max_tokens": 20000,
                   "block_on_poison": True, "fail_closed": True,
                   "allow_schemes": ["http", "https"]},
    "bank-deny": {"allow_hosts": ["*.example.com"],
                  "deny_hosts": ["*.bank.example.com", "bank.example.com"],
                  "block_actions": ["eval"], "confirm_actions": ["click"],
                  "confirm": True, "max_steps": 100, "max_tokens": 12000,
                  "block_on_poison": True, "fail_closed": True,
                  "allow_schemes": ["https"]},
    "permissive": {"allow_hosts": ["*"], "deny_hosts": [], "block_actions": [],
                   "confirm_actions": [], "confirm": False, "max_steps": 1000,
                   "max_tokens": 500000, "block_on_poison": False,
                   "fail_closed": False, "allow_schemes": ["http", "https", "data"]},
    "tight-budget": {"allow_hosts": ["*.shop.example.com"], "deny_hosts": [],
                     "block_actions": ["eval"], "confirm_actions": ["click"],
                     "confirm": True, "max_steps": 8, "max_tokens": 600,
                     "block_on_poison": True, "fail_closed": True,
                     "allow_schemes": ["https"]},
    "https-only": {"allow_hosts": ["*.example.com"],
                   "deny_hosts": ["*.bank.example.com"], "block_actions": ["eval"],
                   "confirm_actions": ["click"], "confirm": True,
                   "max_steps": 150, "max_tokens": 15000, "block_on_poison": True,
                   "fail_closed": True, "allow_schemes": ["https"]},
    "audit": {"allow_hosts": ["*"], "deny_hosts": [], "block_actions": ["eval"],
              "confirm_actions": ["click", "press", "fill"], "confirm": True,
              "max_steps": 300, "max_tokens": 40000, "block_on_poison": True,
              "fail_closed": True, "allow_schemes": ["https"]},
}


def main():
    for name, d in PRESETS.items():
        with open(os.path.join(BASE, name + ".json"), "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=2, sort_keys=True)
    print("%d presets written" % len(PRESETS))


if __name__ == "__main__":
    main()

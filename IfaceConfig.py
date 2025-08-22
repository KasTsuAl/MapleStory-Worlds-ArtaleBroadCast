import json, os
from typing import Optional  # ← 新增

CFG_PATH = os.path.join(os.path.dirname(__file__), "iface.json")

def set_iface(value: str) -> None:
    os.makedirs(os.path.dirname(CFG_PATH), exist_ok=True)
    with open(CFG_PATH, "w", encoding="utf-8") as f:
        json.dump({"iface": value}, f, ensure_ascii=False, indent=2)

def get_iface(default: Optional[str] = None) -> Optional[str]:  # ← 改這裡
    try:
        with open(CFG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            iface = data.get("iface", default)
            if not iface:
                return default
            return iface
    except FileNotFoundError:
        return default
    except Exception:
        return default

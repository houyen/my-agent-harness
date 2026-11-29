"""Vỏ Antigravity CLI cho thanh usage: `statusLine` gọi file này, payload JSON qua stdin, in 2 dòng.

Khuôn định dạng chung theo core.py:
  dòng 1: <model> · ctx N% · lượt: X in / Y out · + $c · tổng $t
  dòng 2: cache: read R · write W · new N · hit H% · K req | phiên: Q req, P% từ cache
Vẫn chuyển payload cho hook statusline của Orca nếu có (~/.orca/agent-hooks/antigravity-statusline.sh).
"""

import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core  # noqa: E402

ORCA_HOOK = os.path.expanduser("~/.orca/agent-hooks/antigravity-statusline.sh")


def chain_orca(raw):
    if os.path.isfile(ORCA_HOOK) and os.access(ORCA_HOOK, os.X_OK):
        try:
            subprocess.run(["/bin/sh", ORCA_HOOK], input=raw, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=5, check=False)
        except (OSError, subprocess.SubprocessError):
            pass


def state_path(session_id):
    sid = "".join(c for c in str(session_id or "default") if c.isalnum() or c in "-_")[:80]
    base = os.environ.get("AGENT_USAGE_STATE_DIR") or tempfile.gettempdir()
    return os.path.join(base, f"agent-usage-antigravity-{sid}.json")


def load_state(path):
    try:
        with open(path, encoding="utf-8") as f:
            s = json.load(f)
        if isinstance(s, dict) and "session" in s:
            return s
    except (OSError, ValueError):
        pass
    return {"last": None, "session": core.new_usage(), "cost_last": None, "turn_cost": 0.0}


def save_state(path, s):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(s, f)
    except OSError:
        pass


def extract_usage(payload):
    cw = payload.get("context_window") or {}
    cu = cw.get("current_usage") or payload.get("current_usage") or payload.get("usage")
    if not isinstance(cu, dict):
        return None
    inp = int(cu.get("input_tokens") or cu.get("prompt_tokens") or 0)
    write = int(cu.get("cache_creation_input_tokens") or cu.get("cache_write_input_tokens") or 0)
    read = int(cu.get("cache_read_input_tokens") or cu.get("cached_tokens") or cu.get("cached_input_tokens") or 0)
    out = int(cu.get("output_tokens") or cu.get("completion_tokens") or 0)
    return inp, write, read, out


def extract_model(payload):
    m = payload.get("model") or payload.get("model_info") or ""
    if isinstance(m, dict):
        return m.get("display_name") or m.get("name") or "Gemini"
    if isinstance(m, str) and m.strip():
        return m.strip()
    return "Gemini"


def extract_pct(payload):
    cw = payload.get("context_window") or {}
    pct = cw.get("used_percentage") or payload.get("used_percentage")
    if pct is not None:
        try:
            return float(pct)
        except (ValueError, TypeError):
            pass
    return None


def line_for(payload):
    model = extract_model(payload)
    pct = extract_pct(payload)
    usage = extract_usage(payload)
    if not usage:
        return core.render(model, pct, None, 0, 0, None)

    inp, write, read, out = usage
    tokens = inp + write + read

    rates = core.load_rates()
    # Normalize model key for rate lookup
    mkey = model.lower().replace(" ", "-").replace("(", "").replace(")", "")
    calc_cost = core.request_cost(rates, mkey, tokens, read, write, out)
    if calc_cost is None:
        # Try generic match like gemini-3.8-flash
        for k in rates.get("models", {}):
            if k in mkey or mkey in k:
                calc_cost = core.request_cost(rates, k, tokens, read, write, out)
                break

    reported_cost = None
    cost_obj = payload.get("cost")
    if isinstance(cost_obj, dict):
        cval = cost_obj.get("total_cost_usd")
        if cval is not None:
            reported_cost = float(cval)
    elif payload.get("estimated_cost_usd") is not None:
        reported_cost = float(payload.get("estimated_cost_usd"))

    path = state_path(payload.get("session_id"))
    s = load_state(path)
    cur = [inp, write, read, out]
    if s["last"] != cur:
        s["last"] = cur
        if reported_cost is not None:
            s["turn_cost"] = reported_cost - s["cost_last"] if s["cost_last"] is not None else reported_cost
            s["cost_last"] = reported_cost
            delta_cost = s["turn_cost"]
        else:
            s["turn_cost"] = calc_cost if calc_cost is not None else 0.0
            delta_cost = s["turn_cost"]
        core.add(s["session"], tokens, read, write, out, delta_cost)
        save_state(path, s)

    tc = s["turn_cost"]
    turn = core.add(core.new_usage(), tokens, read, write, out, tc)
    total_cost = reported_cost if reported_cost is not None else s["session"]["cost"]
    total_unpriced = 0 if reported_cost is not None else s["session"]["unpriced"]
    return core.render(model, pct, turn, total_cost, total_unpriced, s["session"], turn_cost=tc)


def main():
    raw = sys.stdin.buffer.read()
    chain_orca(raw)
    try:
        text = raw.decode("utf-8").strip()
        if not text:
            print(core.render("Gemini", None, None, 0, 0, None))
            return
        payload = json.loads(text)
        if not isinstance(payload, dict):
            raise ValueError("payload không phải object")
        print(line_for(payload))
    except (ValueError, TypeError):
        print(core.render("Gemini", None, None, 0, 0, None))


if __name__ == "__main__":
    main()

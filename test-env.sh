#!/usr/bin/env bash
# test-env.sh — test cho bin/harness_env.py (scrub_env, provider_keys, CLI --check và thực thi subprocess).
set -euo pipefail
cd "$(dirname "$0")"

python3 - <<'PY'
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path("bin").resolve()))
import harness_env as HE

T = P = 0


def check(cond, desc):
    global T, P
    T += 1
    P += bool(cond)
    print(f"  {'ok' if cond else 'NO'}  {desc}")


sample = {
    "PATH": "/usr/bin",
    "HOME": "/tmp/home",
    "GITHUB_TOKEN": "ghp_secret",
    "AWS_SECRET_ACCESS_KEY": "aws_secret",
    "ANTHROPIC_API_KEY": "sk-ant-secret",
    "OPENAI_API_KEY": "sk-openai-secret",
    "CUSTOM_SERVICE_API_KEY": "custom-secret",
    "NORMAL_VAR": "hello",
}

clean = HE.scrub_env(sample)
check("PATH" in clean and "NORMAL_VAR" in clean, "giữ biến thường (PATH, NORMAL_VAR)")
check("GITHUB_TOKEN" not in clean and "AWS_SECRET_ACCESS_KEY" not in clean, "lột GITHUB_TOKEN và AWS_SECRET_ACCESS_KEY")
check("ANTHROPIC_API_KEY" not in clean and "OPENAI_API_KEY" not in clean, "lột provider API keys mặc định")
check("CUSTOM_SERVICE_API_KEY" not in clean, "lột biến lạ khớp hậu tố *_API_KEY")
check("GITHUB_TOKEN" in sample, "không mutate dict gốc")

kept_ant = HE.scrub_env(sample, keep=HE.provider_keys("anthropic/claude-sonnet"))
check("ANTHROPIC_API_KEY" in kept_ant, "provider_keys('anthropic/...') giữ ANTHROPIC_API_KEY")
check("OPENAI_API_KEY" not in kept_ant and "GITHUB_TOKEN" not in kept_ant, "provider_keys vẫn lột key của provider khác")

no_suf = HE.scrub_env(sample, scrub_suffixes=False)
check("CUSTOM_SERVICE_API_KEY" in no_suf and "GITHUB_TOKEN" not in no_suf, "scrub_suffixes=False chỉ lột danh sách cố định")

# CLI --check --json: chỉ in TÊN biến, tuyệt đối không lộ GIÁ TRỊ.
env = {**os.environ, "GITHUB_TOKEN": "TOP_SECRET_VALUE_123", "ANTHROPIC_API_KEY": "SECRET_ANT_456"}
res = subprocess.run(
    [sys.executable, "bin/harness_env.py", "--check", "--json", "--provider", "anthropic"],
    env=env,
    capture_output=True,
    text=True,
    check=True,
)
check("TOP_SECRET_VALUE_123" not in res.stdout and "SECRET_ANT_456" not in res.stdout, "CLI --check không bao giờ in giá trị secret")
parsed = json.loads(res.stdout)
check("GITHUB_TOKEN" in parsed["dropped"] and "ANTHROPIC_API_KEY" in parsed["kept"], "CLI --check phân loại đúng dropped vs kept")

# CLI subprocess execution: subprocess không thấy GITHUB_TOKEN nhưng thấy ANTHROPIC_API_KEY khi --provider anthropic.
sub = subprocess.run(
    [
        sys.executable,
        "bin/harness_env.py",
        "--provider",
        "anthropic",
        "--",
        sys.executable,
        "-c",
        "import os,sys; print(os.environ.get('GITHUB_TOKEN','NONE'), os.environ.get('ANTHROPIC_API_KEY','NONE'))",
    ],
    env=env,
    capture_output=True,
    text=True,
    check=True,
)
check(sub.stdout.strip() == "NONE SECRET_ANT_456", "CLI -- <cmd> chạy subprocess với môi trường đã lột")

print(f"\nTỔNG: {T} test · {P} PASS · {T - P} FAIL")
raise SystemExit(T != P)
PY

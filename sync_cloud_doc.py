"""Publish the cloud check-in script and the current credential into a Tencent Doc.

The cloud sandbox has no WorkBuddy login identity, so the script cannot read a
credential file there. Instead the script source plus the credential are
base64-encoded and stored in a private Tencent Doc; the scheduled task prompt
only carries the doc link and a decode-and-run command.

Rotating an expired token means re-running this script. The task prompt and the
task schedule stay untouched.

Configuration is read from config.json next to this file. Copy
config.example.json and fill in doc_id; the file is gitignored because it points
at a private document.
"""

import base64
import glob
import json
import os
import re
import subprocess
import sys
import time

CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
TEMPLATE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cloud_checkin.py")
PROMPT_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "prompts", "cloud_task_prompt.md"
)
LENGTH_HINT_DRIFT = 0.10


def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as handle:
        return json.load(handle)


CONFIG = load_config()
DOC_ID = CONFIG["doc_id"]
AUTH_PATH = CONFIG.get("auth_path") or os.path.join(
    os.environ["LOCALAPPDATA"],
    "CodeBuddyExtension",
    "Data",
    "Public",
    "auth",
    "Tencent-Cloud.coding-copilot.info",
)


def jwt_exp(token):
    payload = token.split(".")[1]
    payload += "=" * (-len(payload) % 4)
    return json.loads(base64.urlsafe_b64decode(payload))["exp"]


def find_cli():
    root = os.path.join(
        os.environ["USERPROFILE"],
        ".workbuddy",
        "plugins",
        "cache",
        "workbuddy-builtin",
    )
    candidates = glob.glob(
        os.path.join(
            root,
            "tencent-docs-plugin",
            "*",
            "skills",
            "tencent-docs",
            "tencentdocs.py",
        )
    )
    if not candidates:
        raise RuntimeError("tencentdocs.py not found under " + root)
    return max(candidates, key=os.path.getmtime)


def call_cli(method, args):
    cli = find_cli()
    proc = subprocess.run(
        [
            sys.executable,
            cli,
            "tdoc_call",
            "tencent-docs",
            method,
            json.dumps(args, ensure_ascii=False),
        ],
        cwd=os.path.dirname(cli),
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    result = json.loads(proc.stdout)
    if result.get("error"):
        raise RuntimeError(str(result["error"]))
    return result["result"]["structuredContent"]


def read_doc_script():
    """Return the script currently stored in the doc, or None on first publish."""
    res = call_cli("smartcanvas.read", {"file_id": DOC_ID, "format": "mdx"})
    blobs = re.findall(r"[A-Za-z0-9+/=]{100,}", res["content"])
    if not blobs:
        return None
    return base64.b64decode(max(blobs, key=len)).decode("utf-8")


def fmt(ts):
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(ts))


def render(token, uid, domain):
    with open(TEMPLATE_PATH, "r", encoding="utf-8") as handle:
        script = handle.read()
    values = {"TOKEN": token, "UID": uid, "DOMAIN": domain}
    for name, value in values.items():
        script, count = re.subn(
            r'^%s = ".*"$' % name,
            '%s = "%s"' % (name, value),
            script,
            count=1,
            flags=re.MULTILINE,
        )
        if count != 1:
            raise RuntimeError("template assignment not found: " + name)
    return script


def check_length_hint(payload_length):
    """Warn when the base64 length stated in the task prompt drifts from reality.

    The cloud agent has no separator to tell where the blob ends, so it relies
    on the length stated in step 2 of prompts/cloud_task_prompt.md. A stale
    hint risks silent truncation, so flag anything off by more than 10%.
    Returns a list of warning strings, empty when everything is consistent.
    """
    try:
        with open(PROMPT_PATH, "r", encoding="utf-8") as handle:
            prompt = handle.read()
    except OSError:
        return []
    match = re.search(r"长度(?:约|大约)?\s*(\d+)\s*字符", prompt)
    if match is None:
        return []
    stated = int(match.group(1))
    if stated <= 0:
        return []
    drift = abs(payload_length - stated) / stated
    if drift <= LENGTH_HINT_DRIFT:
        return []
    return [
        "cloud_task_prompt.md states the base64 is about %d chars but it is now %d "
        "(%.0f%% off); update the length hint in step 2 or the cloud agent may "
        "truncate the blob" % (stated, payload_length, drift * 100)
    ]


def main():
    with open(AUTH_PATH, "r", encoding="utf-8") as handle:
        cred = json.load(handle)
    token = cred["auth"]["accessToken"]
    uid = cred["account"]["uid"]
    domain = cred["auth"]["domain"]
    new_exp = jwt_exp(token)

    old_script = read_doc_script()
    force = "--force" in sys.argv

    # Render before the staleness check so a drifted length hint is reported even
    # when publishing is skipped.
    updated = render(token, uid, domain)
    payload = base64.b64encode(updated.encode("utf-8")).decode("ascii")
    warnings = check_length_hint(len(payload))
    for line in warnings:
        print("WARNING: " + line, file=sys.stderr)

    if old_script is not None and not force:
        match = re.search(r'^TOKEN = "([^"]+)"$', old_script, flags=re.MULTILINE)
        if match is None:
            raise RuntimeError("stored script has no TOKEN assignment; use --force to overwrite")
        old_exp = jwt_exp(match.group(1))
        if new_exp <= old_exp:
            print(json.dumps({
                "status": "not_updated",
                "reason": "local credential is not newer than the published token",
                "local_exp": fmt(new_exp),
                "cloud_exp": fmt(old_exp),
                "hint": "re-login WorkBuddy and confirm the plaintext credential file was refreshed",
                "warnings": warnings,
            }, ensure_ascii=False))
            sys.exit(1)

    call_cli("smartcanvas.overwrite_page", {"file_id": DOC_ID, "content": payload})

    verified = read_doc_script() == updated

    print(json.dumps({
        "status": "updated" if verified else "verify_failed",
        "days_left": int((new_exp - time.time()) / 86400),
        "new_exp": fmt(new_exp),
        "verified": verified,
        "warnings": warnings,
    }, ensure_ascii=False))
    sys.exit(0 if verified else 2)


if __name__ == "__main__":
    main()

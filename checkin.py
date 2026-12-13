"""Daily WorkBuddy check-in script.

Reads credentials from a local auth JSON file, checks today's status first,
claims only when not yet checked in, retries on transient failures, and
writes a structured JSONL log.
"""

import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

AUTH_PATH = os.environ.get(
    "WB_AUTH_PATH",
    os.path.join(
        os.environ.get("LOCALAPPDATA", ""),
        "CodeBuddyExtension",
        "Data",
        "Public",
        "auth",
        "Tencent-Cloud.coding-copilot.info",
    ),
)
ENDPOINT = os.environ.get("WB_ENDPOINT", "https://www.workbuddy.cn")
LOG_DIR = os.environ.get("WB_LOG_DIR", os.path.join(os.path.dirname(__file__), "logs"))
STATE_PATH = os.environ.get("WB_STATE_PATH", os.path.join(os.path.dirname(__file__), "state.json"))
MAX_ATTEMPTS = int(os.environ.get("WB_MAX_ATTEMPTS", "3"))
BASE_INTERVAL = int(os.environ.get("WB_BASE_INTERVAL", "300"))
BACKOFF = float(os.environ.get("WB_BACKOFF", "2"))
LOG_RETENTION_DAYS = int(os.environ.get("WB_LOG_RETENTION_DAYS", "90"))

LOCAL_TZ = timezone(timedelta(hours=8))


def log(status, message, **extra):
    record = {
        "ts": datetime.now(LOCAL_TZ).isoformat(timespec="seconds"),
        "status": status,
        "message": message,
    }
    record.update(extra)
    os.makedirs(LOG_DIR, exist_ok=True)
    path = os.path.join(LOG_DIR, "checkin-%s.log" % datetime.now(LOCAL_TZ).strftime("%Y-%m"))
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(json.dumps(record, ensure_ascii=False))


def load_credentials():
    data = None
    for _ in range(3):
        try:
            with open(AUTH_PATH, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            break
        except PermissionError:
            time.sleep(1)
    if data is None:
        raise OSError("auth file unreadable after retries")
    token = data["auth"]["accessToken"]
    uid = data["account"]["uid"]
    domain = data["auth"].get("domain") or "www.codebuddy.cn"
    expires_at = int(data["auth"].get("expiresAt", 0))
    return token, uid, domain, expires_at


def post(path, headers, payload=None):
    body = json.dumps(payload or {}).encode("utf-8")
    request = urllib.request.Request(
        ENDPOINT.rstrip("/") + path,
        data=body,
        method="POST",
        headers=headers,
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def build_headers(token, uid, domain):
    return {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Authorization": "Bearer " + token,
        "X-User-Id": uid,
        "X-Domain": domain,
    }


def call_with_retry(path, headers, label):
    last_error = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            result = post(path, headers)
            if result.get("code") == 0:
                return result, attempt
            code = result.get("code")
            message = result.get("msg") or "unknown API error"
            if 400 <= int(code) < 500:
                return {"_error": "business", "code": code, "msg": message}, attempt
            last_error = "%s code=%s msg=%s" % (label, code, message)
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_error = "%s error=%s" % (label, exc)
        if attempt < MAX_ATTEMPTS:
            time.sleep(BASE_INTERVAL * (BACKOFF ** (attempt - 1)))
    return {"_error": "retry_exhausted", "msg": last_error}, MAX_ATTEMPTS


def load_state():
    try:
        with open(STATE_PATH, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return {}


def save_state(state):
    os.makedirs(os.path.dirname(STATE_PATH), exist_ok=True)
    with open(STATE_PATH, "w", encoding="utf-8") as handle:
        json.dump(state, handle, ensure_ascii=False, indent=2)


def clean_logs():
    cutoff = datetime.now(LOCAL_TZ) - timedelta(days=LOG_RETENTION_DAYS)
    if not os.path.isdir(LOG_DIR):
        return
    for name in os.listdir(LOG_DIR):
        if not name.startswith("checkin-") or not name.endswith(".log"):
            continue
        path = os.path.join(LOG_DIR, name)
        if os.path.getmtime(path) < cutoff.timestamp():
            os.remove(path)


def main():
    state = load_state()
    try:
        token, uid, domain, expires_at = load_credentials()
    except (OSError, KeyError, ValueError) as exc:
        log("error", "credential load failed", error=str(exc))
        return 2

    if expires_at and expires_at <= int(time.time() * 1000):
        log("error", "token expired; sign in to WorkBuddy to refresh", expires_at=expires_at)
        return 2

    headers = build_headers(token, uid, domain)
    status, status_attempt = call_with_retry(
        "/v2/billing/meter/checkin-activity-status", headers, "status"
    )
    if status.get("_error"):
        log("error", "status check failed", error=status["msg"], attempts=status_attempt)
        return 1

    data = status.get("data") or {}
    if data.get("today_checked_in"):
        log(
            "skipped",
            "already checked in today",
            total_credits=data.get("total_credits"),
            streak_days=data.get("streak_days"),
        )
        state["last_run"] = datetime.now(LOCAL_TZ).isoformat(timespec="seconds")
        state["last_status"] = "skipped"
        save_state(state)
        return 0

    before = data.get("total_credits", 0)
    result, claim_attempt = call_with_retry("/v2/billing/meter/daily-checkin", headers, "claim")
    if result.get("_error"):
        log("error", "claim failed", error=result["msg"], attempts=claim_attempt)
        return 1

    verify, _ = call_with_retry(
        "/v2/billing/meter/checkin-activity-status", headers, "verify"
    )
    if verify.get("_error"):
        log("error", "verification failed", error=verify["msg"])
        return 1

    after_data = verify.get("data") or {}
    after = after_data.get("total_credits", 0)
    delta = after - before
    # Do not hardcode the reward amount: milestone days grant more than the
    # daily 100 credits, and a fixed expectation would misreport them.
    if after_data.get("today_checked_in") and delta > 0:
        log(
            "success",
            "check-in claimed",
            delta=delta,
            before=before,
            after=after,
            streak_days=after_data.get("streak_days"),
            attempts=claim_attempt,
        )
        state["last_run"] = datetime.now(LOCAL_TZ).isoformat(timespec="seconds")
        state["last_status"] = "success"
        state["last_claimed_date"] = datetime.now(LOCAL_TZ).strftime("%Y-%m-%d")
        save_state(state)
        return 0

    log(
        "suspect",
        "claim returned ok but credit delta unexpected",
        delta=delta,
        before=before,
        after=after,
        today_checked_in=after_data.get("today_checked_in"),
    )
    return 1


if __name__ == "__main__":
    try:
        code = main()
    except Exception as exc:
        log("error", "unexpected failure", error=repr(exc))
        code = 1
    clean_logs()
    sys.exit(code)

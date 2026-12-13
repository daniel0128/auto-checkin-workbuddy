"""Daily WorkBuddy check-in script for the cloud sandbox.

This file is a TEMPLATE. The credential constants below are intentionally empty
and are filled in by sync_cloud_doc.py, which injects the local credential,
base64-encodes the result and writes it into a Tencent Doc. The cloud scheduled
task then reads that doc, decodes it and runs the script.

Only the Python standard library is used, because the cloud sandbox provides
nothing else.
"""

import base64
import json
import sys
import time
import urllib.request

# Filled in by sync_cloud_doc.py. Do not commit real values.
TOKEN = ""
UID = ""
DOMAIN = ""

ENDPOINT = "https://www.workbuddy.cn"
MAX_ATTEMPTS = 3
BASE_INTERVAL = 5
EXPIRY_WARNING_DAYS = 7

HEADERS = {
    "Accept": "application/json",
    "Content-Type": "application/json",
    "Authorization": "Bearer " + TOKEN,
    "X-User-Id": UID,
    "X-Domain": DOMAIN,
}


def token_days_left():
    """Decode the JWT payload and return whole days until expiry."""
    payload = TOKEN.split(".")[1]
    payload += "=" * (-len(payload) % 4)
    exp = json.loads(base64.urlsafe_b64decode(payload))["exp"]
    return int((exp - time.time()) / 86400)


def emit(record):
    """Print one JSON line, always carrying the token expiry state."""
    days = token_days_left()
    record["token_days_left"] = days
    if days <= 0:
        record["warning"] = "TOKEN_EXPIRED"
    elif days <= EXPIRY_WARNING_DAYS:
        record["warning"] = "TOKEN_EXPIRING"
    print(json.dumps(record, ensure_ascii=False))


def call(path):
    """POST an empty body to a billing endpoint, retrying transient failures."""
    for attempt in range(MAX_ATTEMPTS):
        try:
            request = urllib.request.Request(
                ENDPOINT + "/v2/billing/meter/" + path,
                data=b"{}",
                method="POST",
                headers=HEADERS,
            )
            with urllib.request.urlopen(request, timeout=30) as response:
                result = json.loads(response.read().decode("utf-8"))
            if result.get("code") == 0:
                return result
        except Exception:
            pass
        if attempt < MAX_ATTEMPTS - 1:
            time.sleep(BASE_INTERVAL * (2 ** attempt))
    return None


def main():
    status = call("checkin-activity-status")
    if not status:
        emit({"status": "error", "stage": "status"})
        return 1

    data = status.get("data") or {}

    # The server is the source of truth for idempotency.
    if data.get("today_checked_in"):
        emit({
            "status": "skipped",
            "total_credits": data.get("total_credits"),
            "streak_days": data.get("streak_days"),
        })
        return 0

    before = data.get("total_credits", 0)

    if not call("daily-checkin"):
        emit({"status": "error", "stage": "claim"})
        return 1

    verify = call("checkin-activity-status")
    if not verify:
        emit({"status": "error", "stage": "verify"})
        return 1

    after_data = verify.get("data") or {}
    after = after_data.get("total_credits", 0)

    # Any positive delta counts: milestone days grant more than the daily 100.
    ok = bool(after_data.get("today_checked_in") and after > before)
    emit({
        "status": "success" if ok else "suspect",
        "before": before,
        "after": after,
        "delta": after - before,
    })
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

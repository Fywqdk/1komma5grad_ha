#!/usr/bin/env python3
"""Test 1KOMMA5° login on the old gridX platform and find your system ID.

Run on your own computer (Python 3.8+, no extra packages):

    python3 test_login.py you@example.com

The password is asked for and not echoed. Nothing is stored.
After a successful login it prints the two lines for secrets.yaml, with the
JSON and YAML escaping done for you (special characters in the password are
the usual cause of "HTTP 400 ... text/html" from Home Assistant).
"""

import getpass
import json
import sys
import urllib.error
import urllib.request

TOKEN_URL = "https://gridx.eu.auth0.com/oauth/token"
API = "https://api.gridx.de"
LOGIN = {
    "grant_type": "http://auth0.com/oauth/grant-type/password-realm",
    "audience": "my.gridx",
    "client_id": "CrqUiQt6VhwOgWHqkX40CgYNlhABF3dB",
    "scope": "email openid offline_access",
    "realm": "1komma5grad-authentication-db",
}


def call(url, data=None, token=None):
    headers = {"Accept": "application/json"}
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(url, data=body, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read() or b"null")
    except urllib.error.HTTPError as err:
        return err.code, err.read().decode(errors="replace")


def yaml_single_quoted(text):
    """Quote text as a YAML single-quoted scalar ('' escapes a quote)."""
    return "'" + text.replace("'", "''") + "'"


def print_secrets(payload, system_id):
    print("\n--- Paste into secrets.yaml (contains your password, keep it private) ---")
    body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
    print("onekomma5_login_payload: " + yaml_single_quoted(body))
    url = f"{API}/systems/{system_id or 'SYSTEM-ID'}/live"
    print("onekomma5_live_url: " + yaml_single_quoted(url))
    print("--- end ---")


def main():
    user = sys.argv[1] if len(sys.argv) > 1 else input("E-mail: ")
    password = getpass.getpass("Password: ")

    payload = dict(LOGIN, username=user, password=password)
    status, token = call(TOKEN_URL, payload)
    if status != 200:
        print(f"Login failed (HTTP {status}): {token}")
        print("Is it the same e-mail and password you use at my.1komma5.io?")
        sys.exit(1)
    print(f"Login OK. Token expires in {token.get('expires_in')} seconds.")

    first_system = None
    for kind in ("id_token", "access_token"):
        bearer = token.get(kind)
        if not bearer:
            continue
        status, systems = call(API + "/systems", token=bearer)
        print(f"\nGET /systems with {kind}: HTTP {status}")
        if status != 200:
            continue
        for system in systems if isinstance(systems, list) else []:
            sid = system.get("id")
            first_system = first_system or sid
            print(f"  System ID: {sid}  name: {system.get('name')}")
            status, live = call(f"{API}/systems/{sid}/live", token=bearer)
            print(f"  GET /systems/{sid}/live: HTTP {status}")
            print(json.dumps(live, indent=2, ensure_ascii=False)[:3000])
        print(f"\nUse '{kind}' in the Authorization header (the package uses id_token by default).")
        break

    print_secrets(payload, first_system)


if __name__ == "__main__":
    main()

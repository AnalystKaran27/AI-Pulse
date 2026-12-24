"""Collects the news and delivers it to the private site. Used by the scheduled job.

Needs two secrets in the environment: CLOUDFLARE_API_TOKEN (to find the site) and SITE_PASSWORD.
Neither is ever printed.
"""
import hashlib, hmac, json, os, subprocess, sys, tempfile, time, urllib.error, urllib.request
from pathlib import Path

HERE = Path(__file__).parent


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):  # keys must never follow a redirect to another site
        return None


_open = urllib.request.build_opener(NoRedirect).open


def call(url, key, method="GET", body=None):
    head = {"Authorization": "Bearer " + key, "User-Agent": "Groundswell/1.0", "Content-Type": "application/json"}
    with _open(urllib.request.Request(url, data=body, method=method, headers=head), timeout=30) as r:
        return r.read()


def patient(*args, tries=8, wait=5):
    """A password change takes a moment to reach every Cloudflare server, so a refusal is retried."""
    for left in range(tries - 1, -1, -1):
        try:
            return call(*args)
        except urllib.error.HTTPError as e:
            if e.code not in (401, 403) or not left:
                raise
            time.sleep(wait)


def site_address(token):
    api = "https://api.cloudflare.com/client/v4/accounts"
    accounts = json.loads(call(api, token))["result"]
    if len(accounts) != 1:
        sys.exit("The Cloudflare token should cover exactly one account.")
    return f"https://groundswell.{json.loads(call(api + '/' + accounts[0]['id'] + '/workers/subdomain', token))['result']['subdomain']}.workers.dev"


def deliver(site, password):
    key, address = hmac.new(password.encode(), b"collector", hashlib.sha256).hexdigest(), site + "/data/live.json"
    with tempfile.TemporaryDirectory() as d:
        old, new = Path(d) / "old.json", Path(d) / "new.json"
        try:
            old.write_bytes(patient(address, key))
        except urllib.error.HTTPError as e:
            if e.code != 404:  # 404: nothing delivered yet
                raise
        done = subprocess.run([sys.executable, str(HERE / "collect.py"), "--out", str(new)] + (["--previous", str(old)] if old.exists() else []),
                              env={**os.environ, "READER_URL": site + "/think", "READER_KEY": key})
        if done.returncode:
            sys.exit(done.returncode)
        patient(address, key, "PUT", new.read_bytes())
    print("Delivered.")


if __name__ == "__main__":
    try:
        deliver(os.environ.get("SITE_ADDRESS") or site_address(os.environ["CLOUDFLARE_API_TOKEN"]), os.environ["SITE_PASSWORD"])
    except urllib.error.HTTPError as e:
        sys.exit(f"Delivery failed: the server answered {e.code}.")

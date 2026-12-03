"""Appels signés à l'API Oracle, sans dépendance (openssl pour la signature)."""
import base64, email.utils, hashlib, json, os, subprocess, urllib.error, urllib.parse, urllib.request
C = json.loads(os.environ["OCI_CONF"])

def call(service, method, path, body=None, **query):
    host = f"{service}.eu-paris-1.oraclecloud.com"
    target = path + ("?" + urllib.parse.urlencode(query) if query else "")
    h = {"date": email.utils.formatdate(usegmt=True), "host": host}
    names = ["date", "(request-target)", "host"]
    data = None
    if method == "POST":
        data = json.dumps(body).encode()
        h |= {"content-length": str(len(data)), "content-type": "application/json",
              "x-content-sha256": base64.b64encode(hashlib.sha256(data).digest()).decode()}
        names += ["content-length", "content-type", "x-content-sha256"]
    text = "\n".join(f"{n}: " + (f"{method.lower()} {target}" if n[0] == "(" else h[n]) for n in names)
    sig = subprocess.run(["openssl", "dgst", "-sha256", "-sign", os.environ["OCI_CLE"]],
                         input=text.encode(), capture_output=True, check=True).stdout
    h["authorization"] = (f'Signature version="1",keyId="{C["tenancy"]}/{C["user"]}/{C["fingerprint"]}",'
        f'algorithm="rsa-sha256",headers="{" ".join(names)}",signature="{base64.b64encode(sig).decode()}"')
    req = urllib.request.Request(f"https://{host}{target}", data, h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        raw = e.read()
        try: return e.code, json.loads(raw)
        except ValueError: return e.code, {"code": "?", "message": raw[:300].decode("utf8", "replace")}

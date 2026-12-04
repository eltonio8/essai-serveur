"""Un essai de création du serveur gratuit Oracle. Écrit l'issue dans GITHUB_OUTPUT."""
import os, sys
from oci import call, C
SSH = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIBblp+etbU03XBIcWjtSomObZxBYP/F5kLDAzey2bXDt interface-ia"

def kind(status, body):
    """reussi | complet (réessayer en silence) | erreur (à signaler)"""
    if status in (200, 201): return "reussi"
    msg = str((body or {}).get("message", "")).lower()
    if status == 429 or "capacity" in msg: return "complet"
    return "erreur"

def essai():
    t = C["tenancy"]
    s, lst = call("iaas", "GET", "/20160918/instances", compartmentId=t)
    if s != 200: return "erreur", s, lst
    if any(i["lifecycleState"] not in ("TERMINATED", "TERMINATING") for i in lst): return "reussi", 200, {}
    s, b = call("iaas", "POST", "/20160918/instances", {
        "compartmentId": t, "availabilityDomain": "iwyw:EU-PARIS-1-AD-1", "displayName": "interface-ia",
        "shape": "VM.Standard.A1.Flex", "shapeConfig": {"ocpus": 2, "memoryInGBs": 12},
        "sourceDetails": {"sourceType": "image", "imageId": C["image"]},
        "createVnicDetails": {"subnetId": C["subnet"], "assignPublicIp": True},
        "isPvEncryptionInTransitEnabled": True,
        "metadata": {"ssh_authorized_keys": SSH}})
    return kind(s, b), s, b

if __name__ == "__main__":
    assert kind(200, {}) == "reussi"
    assert kind(500, {"message": "Out of host capacity."}) == "complet"
    assert kind(429, {}) == "complet"
    assert kind(404, {"message": "NotAuthorized"}) == "erreur"
    try: k, s, b = essai()
    except OSError as e: k, s, b = "complet", "réseau", {"code": repr(e)}
    print(k, s, "" if k == "reussi" else (b.get("code"), b.get("message")))
    if os.environ.get("GITHUB_OUTPUT"):
        open(os.environ["GITHUB_OUTPUT"], "a").write(f"issue={k}\n") if k != "complet" else None
    sys.exit(k == "erreur")

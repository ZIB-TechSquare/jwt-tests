"""Runs inside the container: starts the API, then plays Alan and a thief (a second client that only holds a copied token)."""
import base64, json, subprocess, sys, time
import httpx

srv = subprocess.Popen([sys.executable, "-m", "uvicorn", "app:app", "--host", "127.0.0.1", "--port", "8000", "--log-level", "warning"])
BASE = "http://127.0.0.1:8000"
for _ in range(50):
    try: httpx.get(BASE + "/docs", timeout=1); break
    except Exception: time.sleep(0.2)
out = {}
alan, thief = httpx.Client(base_url=BASE), httpx.Client(base_url=BASE)   # the thief never sees a password or a cookie
creds = {"username": "alan", "password": "test-password-only"}
def code(r): return r.status_code
def b64(part): return json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))

# 1. anyone can read a token: decode the payload with no key at all
tok = alan.post("/a/login", json=creds).json()["access"]
h, p, s = tok.split(".")
out["header"], out["payload"] = b64(h), b64(p)
out["token_lifetime_s"] = out["payload"]["exp"] - out["payload"]["iat"]

# 2. a copied token logs in as Alan, and logout changes nothing
th = {"Authorization": "Bearer " + tok}
out["a_thief_before_logout"] = code(thief.get("/a/me", headers=th))
out["a_alan_logout"] = code(alan.post("/a/logout", headers=th))
out["a_thief_after_logout"] = code(thief.get("/a/me", headers=th))
out["a_thief_user"] = thief.get("/a/me", headers=th).json()
payload = b64(p); payload["role"] = "admin"          # change the role, keep the old signature
forged = ".".join([h, base64.urlsafe_b64encode(json.dumps(payload).encode()).rstrip(b"=").decode(), s])
out["a_forged_role_admin"] = code(thief.get("/a/me", headers={"Authorization": "Bearer " + forged}))
out["a_seconds_left_when_copied"] = out["payload"]["exp"] - int(time.time())

# 3. the fix: a short access token, a refresh token the server can revoke
r = alan.post("/b/login", json=creds).json()
acc, ref = r["access"], r["refresh"]
tb = {"Authorization": "Bearer " + acc}
t0 = time.time()
out["b_thief_at_2s"] = (time.sleep(2), code(thief.get("/b/me", headers=tb)))[1]
time.sleep(max(0, 11 - (time.time() - t0)))
out["b_thief_at_11s"] = code(thief.get("/b/me", headers=tb))
out["b_thief_refresh_without_refresh_token"] = code(thief.post("/b/refresh", json={"refresh": acc}))
# the worse case: the thief copied the refresh token too
stolen_ref = ref
rot = thief.post("/b/refresh", json={"refresh": stolen_ref})                       # the thief refreshes first
out["b_thief_refreshes_with_copy"] = code(rot)
out["b_alan_refreshes_with_old_token"] = code(alan.post("/b/refresh", json={"refresh": stolen_ref}))   # reuse seen: all revoked
out["b_thief_next_refresh"] = code(thief.post("/b/refresh", json={"refresh": rot.json()["refresh"]}))
srv.terminate()
print(json.dumps(out))

"""JWT test API, 2026-12-22. Two logins side by side, same user, same secret (random at start-up, never printed).
  /a/*  the common mistake: one access token valid for ACCESS_A seconds, logout does nothing on the server
  /b/*  the fix: an access token valid for ACCESS_B seconds + an opaque refresh token the server stores, rotates and can revoke"""
import os, time, secrets, hashlib
import jwt
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

SECRET = secrets.token_hex(32)
ACCESS_A = int(os.environ.get("ACCESS_A", "3600"))   # one hour
ACCESS_B = int(os.environ.get("ACCESS_B", "10"))     # 10 s here stands in for the usual 15 minutes
USERS = {"alan": {"password": "test-password-only", "role": "customer"}}
REFRESH = {}                                          # sha256(refresh token) -> {"sub": ..., "used": bool}
app = FastAPI()

class Login(BaseModel):
    username: str
    password: str

class Refresh(BaseModel):
    refresh: str

def make_access(sub, ttl):
    now = int(time.time())
    return jwt.encode({"sub": sub, "role": USERS[sub]["role"], "iat": now, "exp": now + ttl}, SECRET, algorithm="HS256")

def user_from(authorization):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "no token")
    try:
        return jwt.decode(authorization[7:], SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "expired")
    except jwt.InvalidTokenError:
        raise HTTPException(401, "invalid")

def check(body):
    u = USERS.get(body.username)
    if not u or u["password"] != body.password:
        raise HTTPException(401, "bad login")

@app.post("/a/login")
def a_login(body: Login):
    check(body); return {"access": make_access(body.username, ACCESS_A)}

@app.get("/a/me")
def a_me(authorization: str = Header(None)):
    c = user_from(authorization); return {"user": c["sub"], "role": c["role"]}

@app.post("/a/logout")
def a_logout(authorization: str = Header(None)):
    user_from(authorization); return {"ok": True}      # nothing to delete: the server keeps no session

def new_refresh(sub):
    r = secrets.token_urlsafe(32); REFRESH[hashlib.sha256(r.encode()).hexdigest()] = {"sub": sub, "used": False}; return r

@app.post("/b/login")
def b_login(body: Login):
    check(body); return {"access": make_access(body.username, ACCESS_B), "refresh": new_refresh(body.username)}

@app.get("/b/me")
def b_me(authorization: str = Header(None)):
    c = user_from(authorization); return {"user": c["sub"], "role": c["role"]}

@app.post("/b/refresh")
def b_refresh(body: Refresh):
    h = hashlib.sha256(body.refresh.encode()).hexdigest(); rec = REFRESH.get(h)
    if not rec: raise HTTPException(401, "unknown refresh token")
    if rec["used"]:                                     # a used token shown again: someone has a copy, revoke them all
        for k in [k for k, v in REFRESH.items() if v["sub"] == rec["sub"]]: del REFRESH[k]
        raise HTTPException(401, "reuse detected, all sessions revoked")
    rec["used"] = True
    return {"access": make_access(rec["sub"], ACCESS_B), "refresh": new_refresh(rec["sub"])}

@app.post("/b/logout")
def b_logout(body: Refresh):
    REFRESH.pop(hashlib.sha256(body.refresh.encode()).hexdigest(), None); return {"ok": True}

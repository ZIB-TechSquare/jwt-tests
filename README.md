# JWT Tests

The test behind the **ZIB TechSquare** Short *What Is a JWT? Why a Stolen Token Still Works After Logout* on YouTube: [@zibtechsquare](https://www.youtube.com/@zibtechsquare). One small FastAPI app with two logins side by side, and a script that plays the user and a thief who only holds a copied token.

A JWT is a signed note. Anyone can read it, nobody can change it, and the server keeps no session, so **logging out deletes nothing**: whoever holds the copy is the user until the token expires. This repository measures that, then measures the fix.

## What is here

| File | What it does |
|------|--------------|
| [`app.py`](app.py) | The API. `/a/*` is the common mistake: one access token valid for one hour, and a logout that does nothing on the server. `/b/*` is the fix: a short access token plus a refresh token the server stores, rotates and can revoke |
| [`run_test.py`](run_test.py) | Starts the API, then plays the user (Alan) and a thief that never sees a password or a cookie |
| [`run_test.sh`](run_test.sh) | Runs the whole test three times, each in a fresh throwaway container with no published ports |
| [`results/`](results) | The three runs we measured on 2026-12-22 |

## Run it

You need Docker. Nothing is installed on your machine and nothing is exposed on a port.

```bash
bash run_test.sh        # three runs, about 30 seconds each, printed and saved in ./out
```

Each run starts the API with a new random signing key, so two runs never share a token. Without Docker: `pip install -r requirements.txt`, then `python run_test.py`. The script starts its own server on `127.0.0.1:8000`, so make sure that port is free.

## What we measured

The same in all three runs ([`results/`](results)):

| Step | Result |
|------|--------|
| Token lifetime of the one-hour login (`/a`) | 3,600 s |
| Read the payload with no key at all | works: `sub` is `alan`, `role` is `customer` |
| The copied token, before Alan logs out | **200** |
| Alan logs out, the copy is used again | **200** |
| Payload edited to `role: admin`, old signature kept | **401** |
| Short access token (`/b`), copy used at 2 s | **200** |
| The same copy at 11 s | **401** |
| Access token sent to the refresh endpoint | **401** |
| Thief refreshes first with a stolen refresh token | **200** |
| Alan then tries his old refresh token | **401**, reuse detected, every session of Alan revoked |
| The thief's next refresh | **401** |

The short access token here lasts **10 seconds** so you can watch it expire. It stands in for the usual 15 minutes: the idea is the same, only the wait is shorter.

## The rule

Keep access tokens short-lived, and keep the power to revoke on the server: store refresh tokens (hashed), rotate them on every use, and treat a used refresh token that shows up again as a sign of a copy.

## Change the lifetimes

`app.py` reads two environment variables: `ACCESS_A` (default `3600`) and `ACCESS_B` (default `10`). For a real 15-minute token set `ACCESS_B=900` when you start your own server. `run_test.py` waits 2 s and 11 s, so it only matches the default of 10.

## What this is not

A toy for learning, not a template for production. Refresh tokens live in memory and vanish on restart, the signing key is made at start-up, the password in the code (`test-password-only`) is a test value, and there is no HTTPS, cookie handling, rate limiting or database. Copy the idea, not the file.

Tested with Python 3.14.9, PyJWT 2.15.1, FastAPI 0.168.4, Uvicorn 0.58.0 and httpx 0.29.0.

## Questions and fixes

Found a mistake, or want a topic tested? [Open an issue](https://github.com/ZIB-TechSquare/jwt-tests/issues), or comment on the video.

---

**ZIB TechSquare** — technology built around you. Work with us: zibtechsquare@gmail.com · [github.com/ZIB-TechSquare](https://github.com/ZIB-TechSquare)

Released under the [MIT License](LICENSE).

"""Disposable synthetic Gateway smoke. Never prints credentials, tokens or image bytes."""
import http.cookiejar
import json
import ssl
import secrets
import struct
import urllib.error
import urllib.request
import uuid
import zlib
from pathlib import Path

BASE = "https://localhost:8443"
ORIGIN = BASE
jar = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(
    urllib.request.HTTPCookieProcessor(jar),
    urllib.request.HTTPSHandler(context=ssl.create_default_context(
        cafile=str(Path(__file__).resolve().parents[2] / "secrets" / "tls.crt"))),
)
token = None


def call(method, path, data=None, headers=None):
    request_headers = {"Accept": "application/json", **(headers or {})}
    if token:
        request_headers["Authorization"] = "Bearer " + token
    if method != "GET":
        request_headers["Origin"] = ORIGIN
    body = None
    if isinstance(data, (dict, list)):
        body = json.dumps(data).encode()
        request_headers["Content-Type"] = "application/json"
    elif data is not None:
        body = data
    request = urllib.request.Request(BASE + path, data=body, headers=request_headers, method=method)
    try:
        response = opener.open(request, timeout=15)
    except urllib.error.HTTPError as error:
        response = error
    raw = response.read()
    content = response.headers.get("Content-Type", "")
    parsed = json.loads(raw) if raw and ("json" in content) else raw
    return response.status, parsed


def expect(actual, expected, label):
    if actual != expected:
        raise AssertionError(f"{label}: expected {expected}, got {actual}")
    print(f"PASS {label}: {actual}")


def png():
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    rows = b"".join(b"\x00" + bytes([120, 120, 120]) * 64 for _ in range(64))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 64, 64, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")


expect(call("GET", "/login")[0], 200, "frontend login")
expect(call("GET", "/api/internal/auth/session/validate")[0], 404, "private route hidden")
expect(call("GET", "/api/assets")[0], 401, "protected route rejects anonymous")
email = f"synthetic-gateway-{uuid.uuid4().hex[:12]}@example.invalid"
password = secrets.token_urlsafe(32)
expect(call("POST", "/api/auth/register", {"email": email, "password": password, "fullName": "Synthetic Gateway User"})[0], 201, "register")
status, login = call("POST", "/api/auth/login", {"email": email, "password": password})
expect(status, 200, "login")
token = login["accessToken"]
expect(call("GET", "/api/users/me")[0], 200, "profile")
expect(call("PATCH", "/api/users/me", {"fullName": "Synthetic Updated User"})[0], 200, "profile update")
expect(call("GET", "/api/assets?page=0&size=20")[0], 200, "asset list")
expect(call("GET", "/api/restorations?page=0&size=20")[0], 200, "restoration list")
expect(call("GET", "/api/models")[0], 200, "model catalogue")

boundary = "medrestore-synthetic-" + uuid.uuid4().hex
image = png()
body = (
    f"--{boundary}\r\nContent-Disposition: form-data; name=\"storageMode\"\r\n\r\nTEMPORARY\r\n"
    f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"synthetic.png\"\r\n"
    "Content-Type: image/png\r\n\r\n"
).encode() + image + f"\r\n--{boundary}--\r\n".encode()
status, asset = call("POST", "/api/assets", body, {"Content-Type": f"multipart/form-data; boundary={boundary}"})
expect(status, 201, "image upload")
asset_id = asset["id"]
expect(call("GET", f"/api/assets/{asset_id}")[0], 200, "image metadata")
expect(call("GET", f"/api/assets/{asset_id}/preview")[0], 200, "private preview")
expect(call("GET", f"/api/assets/{asset_id}/download")[0], 200, "private download")

csrf = next(cookie.value for cookie in jar if cookie.name == "medrestore_csrf")
status, refreshed = call("POST", "/api/auth/refresh", headers={"X-CSRF-Token": csrf})
expect(status, 200, "refresh session")
token = refreshed["accessToken"]
expect(call("GET", "/api/users/me")[0], 200, "profile after refresh")
csrf = next(cookie.value for cookie in jar if cookie.name == "medrestore_csrf")
expect(call("POST", "/api/auth/logout", headers={"X-CSRF-Token": csrf})[0], 204, "logout")
expect(call("GET", "/api/users/me")[0], 401, "revoked session rejected")

"""Pure-stdlib RFC 6238 TOTP (2FA) helper — zero extra dependencies."""
import base64
import hashlib
import hmac
import secrets
import struct
import time
from urllib.parse import quote


def generate_totp_secret() -> str:
    """Generate a 160-bit Base32 secret compatible with Google Authenticator / Authy / 1Password."""
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii").rstrip("=")


def _hotp(secret: str, counter: int, digits: int = 6) -> str:
    padded = secret.strip().upper().replace(" ", "")
    padded += "=" * ((8 - len(padded) % 8) % 8)
    key = base64.b32decode(padded, casefold=True)
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code_int = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return str(code_int % (10**digits)).zfill(digits)


def verify_totp(secret: str, code: str, window: int = 1, step: int = 30) -> bool:
    """Verify a 6-digit TOTP code with ±window step clock-skew tolerance in constant time."""
    if not secret or not code:
        return False
    cleaned = str(code).strip().replace(" ", "")
    if len(cleaned) != 6 or not cleaned.isdigit():
        return False
    now_step = int(time.time() // step)
    for delta in range(-window, window + 1):
        try:
            expected = _hotp(secret, now_step + delta)
        except Exception:
            return False
        if hmac.compare_digest(expected, cleaned):
            return True
    return False


def provisioning_uri(secret: str, email: str, issuer: str = "Sankalp") -> str:
    label = quote(f"{issuer}:{email}")
    return f"otpauth://totp/{label}?secret={secret}&issuer={quote(issuer)}&algorithm=SHA1&digits=6&period=30"

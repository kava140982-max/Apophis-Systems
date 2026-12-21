from __future__ import annotations

import base64
import hashlib
import hmac
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any


class SecurityError(ValueError):
    pass


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _unb64(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


@dataclass(frozen=True)
class Principal:
    subject: str
    tenant_id: str
    scopes: frozenset[str]
    issuer: str
    audience: str
    expires_at: int
    token_id: str


def issue_synthetic_token(*, subject: str, tenant_id: str, scopes: set[str], secret: str,
                          issuer: str = "argus-synthetic-idp", audience: str = "argus-recon",
                          token_id: str = "synthetic-token-1", expires_at: int | None = None,
                          now: int | None = None) -> str:
    now = int(now if now is not None else datetime.now(timezone.utc).timestamp())
    payload = {
        "sub": subject, "tenant_id": tenant_id, "scope": " ".join(sorted(scopes)),
        "iss": issuer, "aud": audience, "iat": now,
        "exp": int(expires_at if expires_at is not None else now + 300), "jti": token_id,
    }
    header = {"alg": "HS256", "typ": "JWT"}
    signing_input = _b64(_canonical(header)) + "." + _b64(_canonical(payload))
    signature = hmac.new(secret.encode("utf-8"), signing_input.encode("ascii"), hashlib.sha256).digest()
    return signing_input + "." + _b64(signature)


def verify_synthetic_token(token: str, *, secret: str, issuer: str, audience: str,
                           now: int | None = None) -> Principal:
    try:
        header_raw, payload_raw, signature_raw = token.split(".")
        header = json.loads(_unb64(header_raw))
        payload = json.loads(_unb64(payload_raw))
        signature = _unb64(signature_raw)
    except (ValueError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise SecurityError("invalid token format") from exc
    if header != {"alg": "HS256", "typ": "JWT"}:
        raise SecurityError("unsupported token algorithm")
    signing_input = header_raw + "." + payload_raw
    expected = hmac.new(secret.encode("utf-8"), signing_input.encode("ascii"), hashlib.sha256).digest()
    if not hmac.compare_digest(signature, expected):
        raise SecurityError("invalid token signature")
    current = int(now if now is not None else datetime.now(timezone.utc).timestamp())
    if payload.get("iss") != issuer or payload.get("aud") != audience:
        raise SecurityError("issuer or audience mismatch")
    if not isinstance(payload.get("exp"), int) or current >= payload["exp"]:
        raise SecurityError("token expired")
    required = {"sub", "tenant_id", "jti"}
    if not required.issubset(payload) or not payload["tenant_id"]:
        raise SecurityError("token missing identity claims")
    return Principal(str(payload["sub"]), str(payload["tenant_id"]),
                     frozenset(str(payload.get("scope", "")).split()), str(payload["iss"]),
                     str(payload["aud"]), int(payload["exp"]), str(payload["jti"]))


def authorize(principal: Principal, *, action: str, tenant_id: str) -> None:
    if principal.tenant_id != tenant_id:
        raise SecurityError("tenant isolation denied")
    if action not in principal.scopes:
        raise SecurityError("scope denied")


def enforce_tenant_records(records: list[dict[str, Any]], *, principal: Principal) -> None:
    for record in records:
        if record.get("tenant_id") != principal.tenant_id:
            raise SecurityError("record belongs to another tenant")


def run_secured_gateway(*, token: str, secret: str, records: list[dict[str, Any]],
                        tenant_id: str, action: str, policy: dict[str, Any],
                        as_of: str, received_at: str, run_id: str,
                        audit_store: Any = None, now: int | None = None) -> dict[str, Any]:
    from evidence_gateway import run_gateway

    principal = verify_synthetic_token(token, secret=secret, issuer="argus-synthetic-idp",
                                       audience="argus-recon", now=now)
    authorize(principal, action=action, tenant_id=tenant_id)
    enforce_tenant_records(records, principal=principal)
    result = run_gateway(records, as_of=as_of, received_at=received_at, run_id=run_id, policy=policy)
    if audit_store is not None:
        audit_store.append_event(tenant_id=tenant_id, principal=principal.subject,
                                 event_type="gateway_run", run_id=run_id,
                                 input_digest=audit_store.digest(records),
                                 result_digest=audit_store.digest(result),
                                 policy_version=policy["version"])
    return result

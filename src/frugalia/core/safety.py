# =====================================================================
# FILE:        src/frugalia/core/safety.py
# PURPOSE:     All safety guards in one place: protected namespaces, approval tokens bound to
#              one exact change (HMAC), a guard against drastic cuts, and an append-only audit
#              log. apply_resource_patch calls these; read-only tools call ensure_not_protected.
# SRS:         FR-RM-3, FR-RM-4, FR-RM-5, FR-RM-6, NFR-SEC-4, NFR-SEC-5
# MILESTONE:   M3
# LEARN FIRST: hashing vs HMAC, constant-time comparison, token expiry (TTL), audit logs
#              (Study Guide ch. 7 "Safe automation"; Free Ed. ch. 7 "Remediation")
# DEPENDS ON:  hashlib, hmac, json, time (stdlib), fastmcp.exceptions.ToolError,
#              frugalia.config.get_settings, frugalia.core.models.AuditEntry
# USED BY:     tools/apply_resource_patch.py, tools/analyze_rightsizing.py,
#              tools/identify_spot_candidates.py, tools/detect_zombie_resources.py
# FUNCTIONS:
#   ensure_not_protected(ns: str) -> None
#     WHAT:  raises ToolError if ns is in settings.protected_namespaces.
#     WHY:   never analyse or touch kube-system/monitoring/kagent/opencost (FR-RM-3).
#     TEST:  test_safety.py, test_rightsizing.py, test_apply_patch.py.
#   change_digest(ns: str, deployment: str, patch: dict) -> str
#     WHAT:  sha256 hex of json.dumps({namespace, deployment, patch}, sort_keys=True).
#     WHY:   a fingerprint of the EXACT change; sort_keys makes it independent of dict order.
#     TEST:  test_safety.py (same input -> same digest, other input -> other digest).
#   make_token(digest: str, issued: int | None = None) -> str
#     WHAT:  "<issued unix seconds>.<first 32 hex chars of HMAC-SHA256(secret, issued.digest)>".
#     WHY:   only someone with APPROVAL_SECRET can create a valid token, and it is only valid for
#            this digest (FR-RM-4). `issued` parameter exists so tests can make old tokens.
#     TEST:  test_safety.py.
#   verify_token(token: str, digest: str) -> bool
#     WHAT:  True only if well-formed, younger than token_ttl_seconds and the HMAC matches.
#     HOW:   1. split on "." -> exactly 2 parts, first all digits  2. age check
#            3. recompute HMAC  4. hmac.compare_digest (constant time - no timing leaks).
#     EDGE:  malformed / expired / other digest / issued in the future -> False (never raises).
#     TEST:  test_safety.py: valid; other digest; expired (issued 2h ago); malformed.
#   guard_large_change(before_cpu, before_mem, new_cpu, new_mem) -> None
#     WHAT:  ToolError if new memory < 25% of current, or new values below min floors.
#     WHY:   a 4x memory cut is almost always a bug or a bad metric; demand a human (FR-RM-6).
#     TEST:  test_safety.py (large memory cut raises).
#   audit_log(entry: AuditEntry) -> None
#     WHAT:  appends entry.model_dump_json() + "\n" to settings.audit_log_path (FR-RM-5).
#     TEST:  test_apply_patch.py reads the file back.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py src/frugalia/core/safety.py
#   uv run pytest tests/unit/test_safety.py -q
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """Safety guards: protected namespaces, approval tokens, large-change guard, audit log."""
#
# import hashlib
# import hmac
# import json
# import time
#
# from fastmcp.exceptions import ToolError
#
# from frugalia.config import get_settings
# from frugalia.core.models import AuditEntry
#
#
# def ensure_not_protected(ns: str) -> None:
#     """Raise ToolError if the namespace is protected."""
#     if ns in get_settings().protected_namespaces:
#         raise ToolError(f"namespace '{ns}' is protected; Frugalia will not analyse or change it")
#
#
# def change_digest(ns: str, deployment: str, patch: dict) -> str:
#     """SHA-256 fingerprint of one exact change."""
#     payload = json.dumps({"namespace": ns, "deployment": deployment, "patch": patch}, sort_keys=True)
#     return hashlib.sha256(payload.encode()).hexdigest()
#
#
# def sign(issued: int, digest: str) -> str:
#     """HMAC-SHA256 of 'issued.digest' with the approval secret, first 32 hex chars."""
#     key = get_settings().approval_secret.encode()
#     message = f"{issued}.{digest}".encode()
#     return hmac.new(key, message, hashlib.sha256).hexdigest()[:32]
#
#
# def make_token(digest: str, issued: int | None = None) -> str:
#     """Create an approval token for this digest: '<issued>.<signature>'."""
#     if issued is None:
#         issued = int(time.time())
#     return f"{issued}.{sign(issued, digest)}"
#
#
# def verify_token(token: str, digest: str) -> bool:
#     """True if the token is well-formed, not expired and signed for this digest."""
#     parts = token.split(".")
#     if len(parts) != 2 or not parts[0].isdigit():
#         return False
#     issued = int(parts[0])
#     age = time.time() - issued
#     if age < -60 or age > get_settings().token_ttl_seconds:  # future or expired
#         return False
#     # # compare_digest takes the same time whether the first or last char differs,
#     # # so an attacker cannot guess the signature one character at a time.
#     return hmac.compare_digest(parts[1], sign(issued, digest))
#
#
# def guard_large_change(before_cpu: float, before_mem: float, new_cpu: float, new_mem: float) -> None:
#     """Refuse drastic memory cuts and values below the configured floors."""
#     settings = get_settings()
#     if before_mem > 0 and new_mem < 0.25 * before_mem:
#         raise ToolError("memory cut is larger than 75%; split it into smaller steps")
#     if new_cpu < settings.min_cpu_cores:
#         raise ToolError(f"cpu request below the floor of {settings.min_cpu_cores} cores")
#     if new_mem < settings.min_mem_bytes:
#         raise ToolError(f"memory request below the floor of {settings.min_mem_bytes} bytes")
#     # # before_cpu is accepted for symmetry and future rules (e.g. a CPU cut limit).
#
#
# def audit_log(entry: AuditEntry) -> None:
#     """Append one JSON line to the audit log file."""
#     with open(get_settings().audit_log_path, "a", encoding="utf-8") as f:
#         f.write(entry.model_dump_json() + "\n")
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Comparing signatures with ==: leaks timing information; always hmac.compare_digest.
# - Hashing the patch without sort_keys=True: same change, different digest -> token "invalid".
# - Letting verify_token raise on garbage input. It must return False for anything odd.
# - Keeping APPROVAL_SECRET="change-me" in the cluster: anyone could mint tokens.
# - Logging full tokens in the audit log (store token_id only).
# =====================================================================

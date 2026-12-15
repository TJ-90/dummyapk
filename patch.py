#!/usr/bin/env python3
"""Patch smali of the g8 APK to force premium/unlocked state.

Expects apktool decompiled output in ./apktool (run after `apktool d g8.apk -o apktool`).
Each patch asserts the original marker text exists before replacing.
"""
import re
import sys
from pathlib import Path

BASE = Path(__file__).parent / "apktool"


def patch_method(rel_path: str, method_sig: str, new_body: str, must_contain: list[str]) -> None:
    path = BASE / rel_path
    src = path.read_text()
    for marker in must_contain:
        if marker not in src:
            sys.exit(f"FATAL: {rel_path} missing marker {marker!r} — APK/layout mismatch")
    pattern = re.compile(
        re.escape(method_sig) + r".*?\.end method",
        re.DOTALL,
    )
    matches = pattern.findall(src)
    if len(matches) != 1:
        sys.exit(f"FATAL: {rel_path}: expected exactly 1 match for {method_sig!r}, found {len(matches)}")
    src = pattern.sub(new_body, src, count=1)
    path.write_text(src)
    print(f"patched {rel_path}: {method_sig}")


# 1. Subscription status check -> always premium (status == "active")
patch_method(
    "smali/la5.smali",
    ".method public final a()Z",
    """.method public final a()Z
    .locals 1

    const/4 v0, 0x1

    return v0
.end method""",
    must_contain=["subscription_cache_v1", '"active"'],
)

# 2. Static subscription-state check -> always premium
patch_method(
    "smali/se3.smali",
    ".method public static final q(Lra5;)Z",
    """.method public static final q(Lra5;)Z
    .locals 1

    const/4 v0, 0x1

    return v0
.end method""",
    must_contain=['"active"'],
)

# 3. Module activation check -> all gstore modules active
#    (quote, quote_trial, watermark_removal, multi_entreprise, font, ...)
patch_method(
    "smali/v5.smali",
    ".method public final b(Ljava/lang/String;)Z",
    """.method public final b(Ljava/lang/String;)Z
    .locals 0

    const/4 p0, 0x1

    return p0
.end method""",
    must_contain=["gstore_activated_modules_v1"],
)

print("all patches applied")

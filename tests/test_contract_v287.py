"""Hub v2.6.1 -> v2.8.7 contract regression tests (verified against official tags)."""
from __future__ import annotations

import pytest

from astrbot_plugin_workbuddy_usage.client import (
    HubProtocolError,
    _normalize_standalone_pool,
    validate_accounts,
    validate_analytics,
)
from astrbot_plugin_workbuddy_usage.reporting import (
    TOKEN_ONLY_CHANNELS,
    status_segments,
)
from conftest import make_account, make_analytics, make_model, make_stat


def test_analytics_v287_model_credit_sample_fields_are_ignored():
    window = make_stat(
        total_tokens=100,
        credit=2.5,
        credit_sample_tokens=80,
        credit_sample_credits=2.0,
        credit_sample_requests=4,
    )
    payload = make_analytics(
        [make_account("u1", "n1", "codearts", window)],
        [make_model("m1", window)],
        window,
    )
    payload["realm"] = "codearts"
    parsed = validate_analytics(payload)
    assert parsed["summary"]["window"]["credit"] == 2.5
    assert parsed["models"][0]["window"]["total_tokens"] == 100
    # Sample fields are upstream-internal and never stored on our Stat.
    assert "credit_sample_credits" not in parsed["models"][0]["window"]


@pytest.mark.parametrize("bad_credit", [None, "nan", float("inf"), True])
def test_analytics_credit_still_must_be_finite_number(bad_credit):
    # Upstream v2.8.7 still emits numeric credit (default 0.0) for every realm,
    # including raccoon; a null credit remains a protocol error, not a silent 0.
    bad = make_stat()
    bad["credit"] = bad_credit
    with pytest.raises(HubProtocolError):
        validate_analytics(make_analytics(summary_window=bad))


def test_account_v287_public_additions_pass_and_keep_status_stable():
    raw = {
        "accounts": [
            {
                "uid": "acc-revoked",
                "realm": "cn",
                "enabled": True,
                "tokenExpired": True,
                "needRelogin": True,
                "nonRenewable": True,
                "refreshRevoked": True,
                "refreshRevocationConfirmed": True,  # v2.8.3+
                "creditGuardState": "normal",        # v2.7.0+, default off
                "creditHeld": 0.0,
                "credits": {"remain": 10.0},
            },
            {
                "uid": "acc-normal",
                "realm": "cn",
                "enabled": True,
                "creditGuardState": "normal",
                "creditHeld": 0.0,
            },
        ],
        "usable": 1,
        "text_ready": 1,
        "media_ready": 0,
    }
    parsed = validate_accounts(raw)
    assert len(parsed["accounts"]) == 2
    seg_revoked = status_segments(parsed["accounts"][0], "Asia/Shanghai", None, True)
    assert seg_revoked == "凭证过期，需重新登录"
    assert status_segments(parsed["accounts"][1], "Asia/Shanghai", None, True) == ""


def test_raccoon_v287_hourly_fields_and_session_cap_normalization():
    payload = validate_accounts({
        "accounts": [{
            "uid": "rc-1",
            "nickname": "rc1",
            "disabled": False,
            "needs_relogin": True,
            "session_capped": True,
            "hourly_limit": 40,      # v2.7.9 addition
            "hourly_used": 12,       # v2.7.9 addition
            "credits": {"remain": 66.5, "unit": "积分"},
        }],
        "stats": {},
    })
    norm = _normalize_standalone_pool(payload, "raccoon")
    acct = norm["accounts"][0]
    assert acct["realm"] == "raccoon"
    assert acct["enabled"] is True
    seg = status_segments(acct, "Asia/Shanghai", None, True)
    assert "凭证过期，需重新登录" in seg
    # Raccoon credits remain available for balances even though usage is token-only.
    assert acct["credits"]["remain"] == 66.5
    assert "rc" in TOKEN_ONLY_CHANNELS

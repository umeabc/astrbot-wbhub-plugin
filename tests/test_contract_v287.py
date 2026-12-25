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
    assert seg_revoked == "会话已吊销，需重新授权"
    assert status_segments(parsed["accounts"][1], "Asia/Shanghai", None, True) == ""


@pytest.mark.parametrize("api_key", [False, True])
def test_revocation_badge_requires_non_api_key(api_key):
    # Mirrors upstream hasConfirmedRevocation(a): !!a && !a.apiKey && confirmed === true.
    acct = {
        "uid": "u", "enabled": True, "apiKey": api_key,
        "refreshRevocationConfirmed": True,
    }
    seg = status_segments(acct, "Asia/Shanghai", None, True)
    if api_key:
        assert "会话已吊销" not in seg
    else:
        assert seg == "会话已吊销，需重新授权"


def test_revocation_outranks_token_expired_and_stays_in_wide_windows():
    acct = {
        "uid": "u", "enabled": True,
        "refreshRevocationConfirmed": True,
        "tokenExpired": True, "needRelogin": True,
        "nonRenewable": True,
    }
    for include_live in (True, False):
        assert status_segments(acct, "Asia/Shanghai", None, include_live) == "会话已吊销，需重新授权"
    # Strict boolean check: truthy string must not trigger the badge.
    assert "会话已吊销" not in status_segments(
        {"refreshRevocationConfirmed": "true"}, "Asia/Shanghai", None, True
    )


@pytest.mark.parametrize("non_renewable, expected", [
    ({}, ""),
    ({"nonRenewable": True}, "不可续期"),
    ({"nonRenewable": True, "apiKey": True}, ""),
    ({"nonRenewable": True, "tokenExpired": True}, "凭证过期，需重新登录"),
    ({"nonRenewable": True, "needRelogin": True}, "凭证过期，需重新登录"),
    ({"nonRenewable": False}, ""),
])
def test_non_renewable_badge(non_renewable, expected):
    acct = {"uid": "u", "enabled": True, **non_renewable}
    assert status_segments(acct, "Asia/Shanghai", None, False) == expected


@pytest.mark.parametrize("guard_state, reserve_blocked, expected", [
    ("normal", False, ""),
    ("stale", False, "余额失效"),
    ("blocked", False, "暂停付费"),
    ("existing_only", False, "仅续聊"),
    ("unknown_future_state", False, ""),
    (None, False, ""),
])
def test_credit_guard_state_labels(guard_state, reserve_blocked, expected):
    acct = {"uid": "u", "enabled": True, "creditGuardState": guard_state}
    # Both detailed and wide windows show credit-guard states (no recovery time).
    assert status_segments(acct, "Asia/Shanghai", None, False) == expected
    assert status_segments(acct, "Asia/Shanghai", None, True) == expected


def test_credit_guard_blocked_not_duplicated_with_reserve_blocked():
    acct = {
        "uid": "u", "enabled": True,
        "creditGuardState": "blocked", "reserveBlocked": True,
    }
    assert status_segments(acct, "Asia/Shanghai", None, True) == "保留积分停单"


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

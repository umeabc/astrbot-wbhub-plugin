"""v1.4.0 — 商汤小浣熊 (Raccoon) as a fourth channel, `/wb rc`.

Raccoon (Hub v2.5.0+, default off) has its own pool behind /raccoon/accounts
and its own usage realm. Two upstream facts shape the report:

* usage rows carry tokens but **no per-request credit** (only CodeArts
  implements finish_credit_sample), so the report prints tokens only;
* the roster does report ``credits.remain``, so balances and 可用积分 are real.

`/wb all` is a single realm=all query, which is precisely why it covers
raccoon without a per-channel fan-out — these tests pin that.
"""
from __future__ import annotations

import pytest

from astrbot_plugin_workbuddy_usage.reporting import (
    CHANNEL_REALMS,
    format_report,
    parse_channel_args,
)
from conftest import make_account, make_analytics, make_model, make_stat
from test_channels import ChannelHub, channel_hub, channel_plugin  # noqa: F401
from test_ranges import run, text_of


class TestParsing:
    def test_rc_is_a_channel_with_the_raccoon_realm(self):
        assert parse_channel_args(["rc"]) == ("rc", parse_channel_args(["cn"])[1])
        assert CHANNEL_REALMS["rc"] == "raccoon"

    def test_rc_accepts_ranges_and_the_raccoon_alias(self):
        from astrbot_plugin_workbuddy_usage.reporting import parse_range_arg
        for token in ("0", "1", "7", "month", "all"):
            assert parse_channel_args(["rc", token]) == ("rc", parse_range_arg(token))
        assert parse_channel_args(["raccoon", "7"]) == ("rc", parse_range_arg("7"))
        assert parse_channel_args(["RC", "MONTH"]) == ("rc", parse_range_arg("month"))

    def test_all_still_means_every_channel(self):
        # "all" is the channel, not the raccoon realm; /wb all all is the
        # all-channel all-time view.
        assert parse_channel_args(["all"])[0] == "all"
        assert parse_channel_args(["all", "all"])[0] == "all"


class TestRaccoonReport:
    async def test_prints_tokens_without_a_fabricated_credit_column(
        self, channel_hub, session
    ):
        # The Hub's analytics fold never enriches Raccoon rows with credits.
        for acct in channel_hub.payloads["raccoon"]["accounts"]:
            acct.pop("credits", None)
        plugin = channel_plugin(channel_hub, session)
        text = text_of(await run(plugin, "/wb rc 0"))
        assert text.splitlines()[0] == "商汤小浣熊 当日用量"
        assert "已消耗 Token：4,444" in text
        assert "已消耗积分" not in text          # upstream记录不了每请求积分
        assert "/ 0 积分" not in text
        assert "raccoon- [raccoon]：已消耗 4,444 Token，剩余 8 积分" in text
        assert "shared-model：4,378 Token" in text   # tokens only on model rows
        assert "可用积分：8" in text
        assert len(channel_hub.raccoon_calls) == 1
        assert channel_hub.accounts_calls == [] and channel_hub.codearts_calls == []

    async def test_idle_pool_account_is_listed_with_its_balance(
        self, channel_hub, session
    ):
        channel_hub.raccoon_body["accounts"].append({
            "uid": "idle-raccoon-account", "nickname": "idle",
            "disabled": False, "credits": {"remain": 5},
        })
        plugin = channel_plugin(channel_hub, session)
        text = text_of(await run(plugin, "/wb rc"))
        assert "账号（2）：" in text
        assert "idle-rac [raccoon]：已消耗 0 Token，剩余 5 积分" in text
        assert "可用积分：13" in text

    async def test_wide_windows_keep_tokens_and_drop_the_balance(
        self, channel_hub, session
    ):
        plugin = channel_plugin(channel_hub, session)
        text = text_of(await run(plugin, "/wb rc 30"))
        assert "Token：4,444" in text
        assert "剩余" not in text and "可用积分" not in text
        assert "累计消耗 Token" not in text

    async def test_snake_case_status_fields_are_normalised(
        self, channel_hub, session
    ):
        channel_hub.raccoon_body["accounts"][0].update({
            "disabled": True, "reserve_hit": True,
            "disabled_models": ["raccoon-x", "raccoon-y"],
        })
        plugin = channel_plugin(channel_hub, session)
        text = text_of(await run(plugin, "/wb rc"))
        line = next(l for l in text.splitlines() if l.startswith("raccoon-"))
        assert "【已停用；保留积分停单；已禁用模型：raccoon-x、raccoon-y】" in line

    async def test_needs_relogin_is_reported_in_every_window(self, channel_hub, session):
        channel_hub.raccoon_body["accounts"][0].update({
            "disabled": False, "needs_relogin": True,
        })
        plugin = channel_plugin(channel_hub, session)
        for token in ("0", "30"):
            text = text_of(await run(plugin, f"/wb rc {token}"))
            assert "【凭证过期，需重新登录】" in text

    async def test_cooling_is_a_detailed_view_only_and_never_invents_a_time(
        self, channel_hub, session
    ):
        channel_hub.raccoon_body["accounts"][0].update({
            "cooling": True, "until": "2026-11-05T22:15:00",
        })
        plugin = channel_plugin(channel_hub, session)
        detailed = text_of(await run(plugin, "/wb rc 0"))
        assert "【冷却】" in detailed
        assert "恢复" not in detailed and "22:15" not in detailed
        assert "【冷却】" not in text_of(await run(plugin, "/wb rc 30"))

    async def test_deleted_raccoon_rows_keep_token_usage_and_drop_empty_ones(
        self, channel_hub, session
    ):
        payload = channel_hub.payloads["raccoon"]
        payload["accounts"].extend([
            make_account("gone-raccoon", "gone", "raccoon",
                         make_stat(total_tokens=321, credit=0), {},
                         with_credits=False),
            make_account("empty-raccoon", "empty", "raccoon",
                         make_stat(), {}, with_credits=False),
        ])
        payload["summary"]["window"]["total_tokens"] += 321
        plugin = channel_plugin(channel_hub, session)
        text = text_of(await run(plugin, "/wb rc 7"))
        deleted = next(l for l in text.splitlines() if l.startswith("gone-rac"))
        assert deleted == "gone-rac [raccoon]【已删除】：已消耗 321 Token"
        assert "empty-ra" not in text
        assert "已删除 1 个账号" not in text


    async def test_pool_failure_keeps_analytics_and_prints_dash_for_balance(
        self, channel_hub, session
    ):
        channel_hub.raccoon_status = 503
        for acct in channel_hub.payloads["raccoon"]["accounts"]:
            acct.pop("credits", None)
        plugin = channel_plugin(channel_hub, session)
        text = text_of(await run(plugin, "/wb rc 0"))
        assert text.startswith("商汤小浣熊 当日用量")
        assert "Token：4,444" in text
        assert "剩余 — 积分" in text
        assert "已删除" not in text
        assert len(channel_hub.raccoon_calls) == 1
        assert channel_hub.accounts_calls == []


    async def test_unconfigured_egress_says_so_instead_of_showing_zero_usage(
        self, channel_hub, session
    ):
        # Live v2.6.1 with Raccoon off: /raccoon/accounts is 503 and the realm
        # has no rows. The report must not read like a genuine zero day.
        channel_hub.raccoon_status = 503
        empty = make_analytics([], [], make_stat())
        empty["realm"] = "raccoon"
        channel_hub.payloads["raccoon"] = empty
        plugin = channel_plugin(channel_hub, session)
        text = text_of(await run(plugin, "/wb rc"))
        assert "账号：无账号" in text
        assert "提示：商汤小浣熊 出口未启用或暂不可用。" in text

    async def test_hint_is_absent_when_the_window_has_usage(
        self, channel_hub, session
    ):
        # Pool down but analytics still has rows: the numbers stand on their
        # own, so no hint (and no misleading "0 积分").
        channel_hub.raccoon_status = 503
        plugin = channel_plugin(channel_hub, session)
        text = text_of(await run(plugin, "/wb rc"))
        assert "Token：4,444" in text
        assert "提示：" not in text

    async def test_workbuddy_roster_failure_never_claims_the_egress_is_off(
        self, channel_hub, session
    ):
        # Same shape as the rc case — empty window, roster down — but cn is not
        # a standalone pool, so "出口未启用" would be a false statement.
        channel_hub.accounts_status = 503
        empty = make_analytics([], [], make_stat())
        empty["realm"] = "cn"
        channel_hub.payloads["cn"] = empty
        plugin = channel_plugin(channel_hub, session)
        text = text_of(await run(plugin, "/wb cn"))
        assert "账号：无账号" in text
        assert "提示：" not in text


class TestAllChannelIncludesRaccoon:
    async def test_all_totals_are_the_union_of_every_channel(self, channel_hub, session):
        plugin = channel_plugin(channel_hub, session)
        all_text = text_of(await run(plugin, "/wb all"))
        # 1111 (cn) + 2222 (intl) + 3333 (codearts) + 4444 (raccoon)
        assert "全渠道当日已消耗 Token：11,110" in all_text
        assert "shared-model：11,044 Token" in all_text

        by_channel = {}
        for token in ("cn", "int", "hw", "rc"):
            by_channel[token] = text_of(await run(plugin, f"/wb {token}"))
        for token, expected in (("cn", "1,111"), ("int", "2,222"),
                                ("hw", "3,333"), ("rc", "4,444")):
            assert f"已消耗 Token：{expected}" in by_channel[token]

    async def test_all_reads_one_unfiltered_query_not_a_sum(self, channel_hub, session):
        channel_hub.analytics_calls.clear()
        plugin = channel_plugin(channel_hub, session)
        await run(plugin, "/wb all")
        assert [c["realm"] for c in channel_hub.analytics_calls] == ["all"]
        assert channel_hub.raccoon_calls == []

    async def test_raccoon_rows_do_not_leak_into_the_other_channels(
        self, channel_hub, session
    ):
        plugin = channel_plugin(channel_hub, session)
        for token, expected in (("cn", "1,111"), ("int", "2,222"), ("hw", "3,333")):
            text = text_of(await run(plugin, f"/wb {token}"))
            assert "4,444" not in text
            assert "raccoon-accou" not in text

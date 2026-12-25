# brief.md — 安装、配置、实现与上游契约记录

> 本文件是**仓库级说明文档**，随源码传 GitHub，但**不随插件 zip 打包发布**（`.gitattributes` 已设置 `brief.md export-ignore`）。
> 日常命令速查见 [README.md](https://github.com/umeabc/astrbot-wbhub-plugin/blob/main/README.md)；详细输出格式、示例、状态词表、安装配置与契约记录都在本文件。

## 功能

| 能力 | 说明 |
| --- | --- |
| `/wb [渠道] [参数]` | 输出用量报表（渠道 `cn`/`int`/`hw`/`rc`/`all`，默认 `cn`；不填参数为当日，`0` 同默认、`1` 最近 24 小时、`3`/`7`/`30` 近 N 天、`week`/`month`/`all` 选区间，`help` 看帮助）。一次一条，过长则分页 |
| `/wbdiag` | 自诊断：打印插件看到的适配器、发送者 ID、群 ID、是否管理员、判定结果。**不受白名单限制**，被拒绝的人也能用它排查 |
| 账号状态 | 熔断 / 降级 / 冷却 / 单模型 429 / 额度用满 / 风控限制 / 凭证过期 / 停单 / 已禁用模型 / 连续失败，正常账号不显示任何多余字符 |
| 分页 | 账号或模型很多时按行分页成多条消息（`[WorkBuddy i/N]`），**不截断任何一条** |

## 安装

### 方式一：上传 zip（推荐）

从 [Releases](https://github.com/umeabc/astrbot-wbhub-plugin/releases) 下载 `astrbot_plugin_workbuddy_usage-*.zip`，在 AstrBot 面板「插件 → 安装插件（+）→ 从文件安装」上传，然后重载插件。

### 方式二：git clone

```bash
cd AstrBot/data/plugins
git clone https://github.com/umeabc/astrbot-wbhub-plugin.git
# 仓库根即插件目录时，把目录改名为 astrbot_plugin_workbuddy_usage
mv astrbot-wbhub-plugin astrbot_plugin_workbuddy_usage
```

依赖由 AstrBot 按 `requirements.txt` 自动安装：

```
aiohttp>=3.9,<4
tzdata>=2024.1
```

本插件不使用 `requests`（AstrBot 项目规则），只用 `aiohttp`。

## 配置

| 键 | 默认 | 说明 |
| --- | --- | --- |
| `base_url` | `http://127.0.0.1:8788` | Hub 源站，只填协议+主机+端口（8788 是 Hub 默认端口）。**Hub 不在本机时要改成实际地址**；不可在聊天中覆盖 |
| `proxy` | （空） | 可选出站 HTTP/HTTPS 代理，如 `http://127.0.0.1:8080`；留空直连 |
| `panel_password` | `admin`（secret） | Hub 面板登录密码。`admin` 是 Hub 出厂默认值，改过密码就要同步改这里 |
| `panel_token` | （空，secret） | 可选，预获取的 `X-Panel-Token`；配了密码时 401 后会自动续期一次 |
| `timeout_seconds` | 15.0 | HTTP 总超时（1..120） |
| `default_timezone` | `Asia/Shanghai` | 计算区间起点（当日 0 点、本周一、本月 1 日）所用时区（IANA 名） |
| `allowed_platforms` | `[]` | 允许使用的消息平台（如 `telegram`、`aiocqhttp`）。留空 = 不限制平台 |
| `allowed_users` | `[]` | 允许查询的用户 ID（各平台的发送者 ID）。**空 = 拒绝所有非管理员** |
| `allowed_groups` | `[]` | 允许查询的群/频道 ID。群里非管理员要求「用户 ID」和「群 ID」**同时**命中 |
| `allowed_qq_users` / `allowed_qq_groups` | `[]` | **旧键名**，等价于 `allowed_users` / `allowed_groups`，保留向后兼容（与新键取并集） |
| `allow_admin` | `true` | AstrBot 管理员可绕过白名单（不能绕过平台限制） |
| `allow_private` | `true` | 是否允许私聊查询（管理员同样受此约束） |
| `cooldown_seconds` | 10 | 同一发送者的查询间隔（0..3600） |
| `max_message_chars` | 1800 | 单页字符上限（300..4000） |
| `max_lines_per_message` | 35 | 单页行数上限（5..100） |
| `max_response_bytes` | 5242880 | Hub JSON 响应上限（65536..52428800） |
| `update_notice` | `true` | 在 `/wb` 末尾提示网关有新版本（需网关能访问 GitHub） |
| `update_check_interval_hours` | 6 | 后台检查网关新版本的最小间隔（小时，1..168） |

## 详细用法与输出说明

> 本节省略自 README，完整保留各渠道口径、输出模板差异、示例、网关更新提示、账号状态词表与多平台规则。

### 渠道补充说明

五种渠道都支持下表中的区间参数。`/wb 0` 与 `/wb cn 0`、`/wb 7` 与 `/wb cn 7` 完全等价；国内版沿用 `WorkBuddy` 报表标题，国际版、CodeArts、商汤小浣熊、全渠道分别使用 `WorkBuddy 国际版`、`CodeArts`、`商汤小浣熊`、`WorkBuddy 全渠道`。

**`/wb all` 优先解释为渠道选择，即全渠道当日。** 旧版用它查询全部时间的写法需改成 `/wb cn all`；全渠道全部时间用 `/wb all all`。`/wb help` 可查看渠道说明和示例。

全渠道报表不显示积分、账号明细、余额或账号状态；需要这些信息时，分别查询 `cn`、`int`、`hw`、`rc`。渠道选择不新增配置项，也不改变权限、冷却和分页规则。

**`/wb all` 只发一次 `realm=all` 查询**，由 Hub 侧关闭 realm 过滤后再折叠，因此天然覆盖当时存在的每个出口（含 v2.5.0 才加入的小浣熊，以及以后新增的出口），**不是**把几个渠道分别查询再相加。各渠道单独查询时按 `realm=cn/intl/codearts/raccoon` 精确过滤，互不串号。

> **商汤小浣熊（`rc`）**：Hub **v2.5.0** 起新增的第四出口（`realm="raccoon"`，默认关闭），有独立账号池与 `/raccoon/accounts`，**不在 `/accounts?realm=all` 里**，所以 `cn` / `int` 的账号、余额与已删除判定不受影响。它的 usage 行**只记 Token、不记每请求积分**（截至 Hub v2.8.7，仍只有 CodeArts 实现了 `finish_credit_sample` 的积分结算），因此 `rc` 报表按 Token 出账：不打印「已消耗积分」，账号行是 `已消耗 A Token，剩余 B 积分`，模型行是 `X Token`；余额与「可用积分」照常显示，因为账号池本身报告 `credits.remain`。出口未启用或该池接口不可用时，`/wb rc` 仍会正常查询统计，并在末尾追加 `提示：商汤小浣熊 出口未启用或暂不可用。`（仅当窗口内没有任何用量时出现；有用量则不打扰）。`hw` 同理。

CodeArts 自 Hub **v2.1.2** 起会记录请求积分，插件恢复显示「已消耗积分：X」、账号行「已消耗 A Token / B 积分，剩余 C 积分」与模型行「X Token / Y 积分」；宽区间显示消耗积分但不显示当前余额。旧版 Hub（≤v2.1.1）的 `credit=0` 仍显示为 0；接口没有可靠的区间记录能力标记，无法区分历史未记录与真实零消耗，因此不作启发式判断。已删除但窗口内有 Token 消耗的账号仍保留，`cn`、`int` 账号模板不变。

### 区间模板与示例输出

单渠道的「当日模板」与「区间模板」的差别不只是标题（v1.3.4）：

| 视图 | 累计消耗 Token | 可用积分（所选渠道账号余额合计） | 账号剩余积分 | 429 / 风控等实时状态 |
| --- | --- | --- | --- | --- |
| `/wb`、`/wb 0`、`/wb 1` | 显示 | 显示 | 显示 | 显示 |
| `3`/`7`/`30`/`week`/`month`/`all` | 不显示 | 不显示 | 不显示 | 不显示 |

原因：这三项都是「此刻」的状态，和一段区间的消耗放在一起容易被读成同一时刻；宽窗口只保留与区间有关的消耗数据。

「实时状态」指**带恢复时间的那些**：上游风控限制、熔断、降级、冷却、单模型 429 / 额度用满，以及「近期429」历史兜底。**结构性状态**不受影响，宽窗口里照样显示：会话已吊销 / 凭证过期 / 不可续期、已停用、保留积分停单、余额失效 / 暂停付费 / 仅续聊、当日限额停单、积分达限、已禁用模型、连续失败。

CodeArts 的 `cooling=true` 在不填参数、`0`、`1` 时只显示 `【冷却】`，宽窗口隐藏；上游 `until` 没有时区，插件不据此推算恢复时间。

`/wb 1` 是**滚动 24 小时**窗口，会跨两个日历日（例如 11-08 ~ 11-09），因此数字必然与 `/wb`（今天 00:00 起）不同；它同时保留累计 Token / 可用积分 / 账号余额 / 实时状态。

`/wb 7` 的示例输出（没有累计/余额/429，模型行同时给 Token 与积分）：

```
WorkBuddy 近 7 天用量
2026-10-26 ~ 2026-11-01
近 7 天已消耗 Token：128,904
近 7 天已消耗积分：412.6
账号（2）：
a1b2c3d4 [cn]：已消耗 38.19 积分
dead0000 [cn]【已删除】：已消耗 1.2 积分
使用模型统计：
deepseek-v4.1-flash：91,204,553 Token / 69.93 积分
```

> 已删除的账号不再只报「已删除 N 个账号」：**窗口内有过消耗**的已删除账号会以 `【已删除】` 单独成行（余额一栏省略），这样上面的合计能对得上。WorkBuddy 沿用按积分判断消耗的规则；CodeArts 只要有 Token 或积分消耗就保留。没有消耗的已删除账号不显示。

其它任何参数（如 `/wb 5`、`/wb 3 7`、`/wb xx 7`）只会回一句「参数错误：…。请输入 /wb help 查看正确参数填法。」——**不请求 Hub，也不占用查询冷却**。

当日报表示例：

```
WorkBuddy 当日用量
2026-10-21
当日已消耗 Token：22,421,758
当日已消耗积分：79.97
累计消耗 Token：2,091,356,813
可用积分：8467.76
账号（3）：
a1b2c3d4 [cn]：已消耗 38.19 积分，剩余 4288.97 积分
e5f6a7b8 [cn]：已消耗 34.64 积分，剩余 3478.61 积分
c9d0e1f2 [cn]【近期429（code 14003，当前未限制）】：已消耗 0 积分，剩余 528.18 积分
使用模型统计：
deepseek-v4.1-flash：91,204,553 Token / 69.93 积分
glm-5.3-flash：12,310,000 Token / 10.04 积分
```

- **账号只显示 UUID 前 8 位**（脱敏）；昵称不显示（在部分部署里昵称就是手机号）。
- **`剩余` 是该账号当前的积分余额**，与 `已消耗` 是两回事。
- 「使用模型统计」是**所选渠道内跨账号汇总**，`all` 则汇总全渠道。Hub 不提供「账号 × 模型」的积分分解，插件**不会伪造或按比例推算**。
- 累计 Token 取自同一响应体的 `summary.all_time`，与当日数据天然同一时刻。
- **可用积分**是**所选渠道所有账号** `credits.remain` 的合计（含当前没有消耗、因而不在列表里的账号）；一个余额都读不到时显示 `—`，不会假装是 0。CodeArts 的余额由独立账号接口补充。

### 网关更新提示（v1.2.0）

`/wb` 报表的**最后一行**（在「使用模型统计」和任何「警告：」之后）可能是：

```
网关有更新，最新版本号v1.7.25
```

- 只有当 Hub 的 `/updates` 报告了**确实比当前版本新**的版本号时才显示；网关已是最新（或版本数据缺失 / 无法解析 / `/updates` 请求失败）时**什么都不打印**，报表与旧版逐字节一致。
- 插件每次 `/wb` 都会读一次廉价的 `GET /updates`，并按 `update_check_interval_hours` 的**时间节流**在**后台**调用一次 `POST /updates/check`（只读 GitHub，不安装任何东西），结果在**下一次** `/wb` 中体现，本次回复不变。
  之所以按时间而不是"有没有数据"来节流：Hub 会把检查结果落盘，一旦拿到过版本号就不会再自动检查；若按"缺数据"触发，提示会永久停在旧版本上。
- 插件自己做节流的手动检查，因此 Hub 面板里的「更新检查」开关保持关闭即可；前提是 **Hub 所在机器能访问 GitHub**，否则检查只会静默失败，不影响报表。
- 关闭 `update_notice` 后，`GET /updates` 与后台检查都完全不发。

### 账号状态词表

正常账号**不显示任何状态内容**。出现下列情况时，会在 `[区域]` 之后以【】追加（内部的时间等细节仍用全角括号），多个状态用 `；` 连接：

| 状态 | 触发条件 | 含恢复时间 |
| --- | --- | --- |
| `会话已吊销，需重新授权` | Hub v2.8.3+ 确认上游已吊销会话（`refreshRevocationConfirmed=true` 且非 API Key 账号），优先于普通「凭证过期」 | — |
| `凭证过期，需重新登录` | 凭证失效（`tokenExpired` / `needRelogin`）且未确认吊销 | — |
| `不可续期` | 缺少可用 refresh token（`nonRenewable=true` 且非 API Key），但当前凭证尚未过期、未吊销 | — |
| `已停用` | 账号被关闭 | — |
| `上游风控限制，MM-DD HH:MM 恢复` | 上游账号级风控（403 / code 11140），按小时计、重启不消失 | ✅ |
| `熔断，… 恢复` | 连续硬失败触发熔断 | ✅ |
| `降级，… 恢复` | 降级期 | ✅ |
| `冷却，… 恢复` | 通用冷却 | ✅ |
| `{模型}被429，… 恢复` | 该模型被上游临时限流 | ✅ |
| `{模型}额度用满，… 恢复` | 该模型额度耗尽（上游 code 6004），与临时限流区分 | ✅ |
| `保留积分停单` | 余额跌破保留阈值而暂停接单 | — |
| `余额失效` | Hub v2.7.0+ 付费预检判定余额未知或已过期（`creditGuardState=stale`） | — |
| `暂停付费` | `creditGuardState=blocked`（若已显示「保留积分停单」则不重复） | — |
| `仅续聊` | `creditGuardState=existing_only`，仅允许继续已有会话 | — |
| `当日限额停单` | 触发日 Token / 日积分护栏 | — |
| `积分达限（仅免费模型）` | 日积分护栏命中，仅剩免费模型可用 | — |
| `已禁用模型：a、b` | 运维为该账号手工禁用的模型（超过 6 个显示 `等 N 个`） | — |
| `连续失败 N 次（W 秒窗口）` | N ≥ 2 且尚未熔断，作为触发熔断前的预警 | — |
| `近期429（code N，当前未限制）` | 历史错误兜底：只剩陈旧的 `lastError`，当前**没有任何**限制 | — |

最后一条值得解释：Hub 的 `lastError` 是**历史记录**，冷却结束后仍会保留到下一次成功请求。所以一个账号可能"看起来被 429 了"，但实际上冷却早已过期、当前完全可用 —— 这时插件只会如实标注「当前未限制」，**不会给一个假的解封时间**。

### 多平台

- 白名单里填的是**该平台自己的**发送者 / 群 ID：Telegram 的数字用户 ID、QQ 的 QQ 号等互不通用。用 `/wbdiag` 在目标平台里发一条即可看到插件读到的 ID。
- 群聊 / 频道查询要求发送者与群**同时**命中 `allowed_users` 与 `allowed_groups`。
- `allowed_platforms` 可限制哪些平台允许使用（如只填 `["aiocqhttp"]` 则 Telegram 会被拒绝）；留空则不限制。

## 安全

- `panel_password` / `panel_token` 标记为 secret，仅在 WebUI 中掩码显示；配置文件中是**明文**存储。
- 这组凭据等价于 Hub 的**管理权限**（能读账号与用量），请妥善保护 AstrBot 的配置与备份。
- Hub 出厂面板密码是 `admin`，部署后应尽快修改，并同步更新插件配置。
- 插件默认使用 HTTP 明文访问 Hub，建议放在可信内网，或用 HTTPS 反向代理。
- 插件**从不修改 Hub 的账号、号池、设置或账本数据**：读取的接口只有 `/usage/analytics`、`/accounts`、`/codearts/accounts`、`/raccoon/accounts`、`/updates`。仅有的非 GET 请求是面板会话的 `/panel/login`（登录）与 `/panel/logout`（登出），以及开启 `update_notice` 时按节流后台调用一次 `POST /updates/check`（只让 Hub 向 GitHub 查一次最新版本号并缓存结果，**绝不安装或更新任何文件**；把 `update_notice` 设为 `false` 后这两项更新请求都不再发送）。

## 离线探测（不经过 QQ）

AstrBot 主机上可直接用自带 CLI 验证到 Hub 的链路：

```bash
# 默认指向 http://127.0.0.1:8788，密码回落到出厂默认 admin
python tools/probe_hub.py --timezone Asia/Shanghai

# Hub 在别的机器 / 改过密码时：
WB_HUB_PASSWORD='<面板密码>' python tools/probe_hub.py \
    --base-url http://192.0.2.10:8788 --timezone Asia/Shanghai
```

- 密码只从环境变量 `WB_HUB_PASSWORD` 读取（也可用 `WB_HUB_PANEL_TOKEN` 传预获取 token），**绝不接受命令行参数**，避免留在 shell 历史里。
- 会打印实际使用的时间窗口（起止时间 + 原始 epoch + 用的是 Hub 时钟还是本机时钟），便于核对。
- 退出码：`0` 正常 / `2` 传输失败 / `3` 认证失败 / `4` 格式不兼容。

## 实现要点

- **区间终点永远是 Hub 时钟的「现在」，区间起点按 `default_timezone` 切**：`3`/`7`/`30` 从 N-1 天前的 0 点起，`week` 从周一 0 点起，`month` 从 1 日 0 点起，`all` 不设下界。窗口时间戳直接发给 Hub 的 `range=custom`，所以不受 Hub 所在机器时区影响。
- **「当日」以 Hub 的时钟为准，而且只用"刚刚这次响应"的时钟**。Hub 的 HTTP 响应带标准 `Date` 头（UTC，无歧义），插件据此换算配置时区的日历日；即便 AstrBot 跑在 UTC 容器、或宿主机时钟漂移，窗口也不会错。每次 `/wb` 先请求账号接口（`hw` 为 `/codearts/accounts`，其它渠道为 `/accounts?realm=all`，顺带取得本次响应的 `Date`）再计算窗口；超过 5 秒的旧 `Date` 一律不参与计算 —— 否则窗口会停在上一次查询的时刻，把"当时的用量"当成"现在的用量"重复报出来（v1.3.2 修复）。账号接口不可用时退回本机时钟，再用 `/usage/analytics` 响应里的 `Date` 校正一次。
- 响应体按固定大小**分块读到 EOF** 再解析（aiohttp 的 `read(n)` 在拿到部分缓冲时就会返回，单次大 `read` 会偶发截断）。
- 积分以 `Decimal` 解析与聚合，聚合过程不取整，仅在显示时按 6 位小数四舍五入并去掉尾零。
- `/usage/analytics` 的 `realm` 分别传 `cn`、`intl`、`codearts`、`raccoon`、`all`（`all` 由 Hub 侧 `realm_scope("all")` 转成不过滤）。`cn`/`int` 的账号从 `/accounts?realm=all` 取得后按 `realm` 筛选；CodeArts 独立调用 `/codearts/accounts`，补齐余额和没有用量的账号。
- **CodeArts 口径来自 Hub v1.10.9 源码**：`wb_codearts.py:382-383` 的账号对象固定 `realm="codearts"`、`product="codearts"`，但账号公开视图（488-515 行）没有返回这两个字段；插件根据独立接口补上 `realm`。`wb_proxy.py:24922-24931` 的 CodeArts 请求处理传入 `realm="codearts"`，1581 行将其写入 usage 行的 `realm` 字段，因此 `hw` 按该 `realm` 查询统计，而非按 `platform` 或模型名猜测。
- **全渠道只取一次 analytics**：直接使用 `summary.window`、`summary.all_time` 与 `models[]`，不分别请求三种渠道再相加，也不额外请求 CodeArts 账号接口。各渠道正常查询仍为 1 次账号请求 + 1 次 analytics 请求；登录、续期、时钟校正重试及原有更新提示请求另计。
- CodeArts 账号接口可能按账号查询上游信息（Hub 缓存 60 秒，单次超时 8 秒）；接口失败时记录日志并降级，历史用量仍可显示，余额和状态可能缺失。
- **已删除账号按行列出**：对应渠道账号接口里已经不存在的 uid，只要在查询窗口内有消耗，就保留成 `【已删除】` 行（没有余额），不再只打印一个数量——否则区间合计对不上账。

## 测试与打包

```bash
python -m pytest tests -q
```

全部离线运行（本地 aiohttp stub + 源码形状夹具），**不访问任何真实网络、不需要可用的代理或 Hub**。

打包发布 zip 使用 `git archive --format=zip --prefix=astrbot_plugin_workbuddy_usage/ <tag>`（去掉目录条目，仅保留文件）：

- `.gitattributes` 中的 `brief.md export-ignore` 保证 `git archive` 不会把 `brief.md` 放进压缩包。
- `README.md`、`metadata.yaml`、`LICENSE`、运行时代码（`main.py` / `client.py` / `reporting.py` / `models.py` / `_conf_schema.json` / `requirements.txt`）、`tools/probe_hub.py` 与离线测试 `tests/` 会打入包内；测试在解压后的包内同样全部通过。

## 兼容性（上游契约对照）

- **AstrBot**：基于 4.16+ 的插件 API（`Star` / `filter.command` / `AstrBotConfig`）。已在真实实例上跑通命令路径。
- **WorkBuddy Hub**：当前契约基线为上游**官方正式发布 tag [v2.8.7](https://github.com/niyouqianma/workbuddy2api-hub/tree/v2.8.7)**（并在运行 v2.8.6 的实例上真机复核）；下方先列本轮对照结论，历史各轮对照记录见文末「附录：历史契约对照」（旧版本新增状态字段缺失时，对应状态不显示；`hw` 需要 Hub 支持 CodeArts 统计及账号接口）：
  - **v2.6.1 → v2.8.7（契约同步 + 新增状态词）**：下载官方 tag `v2.6.1` 与 `v2.8.7` 源码做 AST 逐函数对照，并在运行 **v2.8.6** 的真机实例上跑通插件完整命令路径。结论：本插件消费的面板接口契约**没有破坏性变化**，无需放宽校验或改查询逻辑。v1.4.0 完成无代码改动的契约核对与文档拆分；**v1.4.1** 在此基础上把 Hub 新增的状态字段渲染为专属词（见下一条）。
  - **源码布局与双内核**：v2.7.1 起 Python 源码从仓库根目录移入 `backend/`；v2.7.0 起可选 Go 原生网关内核接管推理调度与 SQLite 结算，Python 继续提供管理面板。插件只走 Python 面板 HTTP 管理接口，与 Go / Python 推理内核选择无关。
  - **鉴权不变**：`POST /panel/login` 仍返回 `{ok: true, token: ...}` 并带标准 RFC 7231 `Date` 响应头（Hub 时钟机制依赖它）；后续请求带 `X-Panel-Token`，401 时重登并重放一次、以及 `/panel/logout` 均不变。`/usage/analytics`、`/accounts`、`/updates` 等 GET 仍接受会话 token。
  - **`/usage/analytics`**：`_new_analytics_stat()` / `_analytics_row_values()` / `_finalize_analytics_stat()` / `realm_scope()` **逐字节相同**；`range_window()` 与 `row_matches_realm()` 仅把模块内函数调用改为 `app.` 前缀（拆分模块后的导入解耦），语义逐行等价——`range=custom` 仍按 epoch 秒解释，`since=0` 仍被 `_epoch_or_none()`（`value in (None, "", False)` 对 `0` 成立）视为「无下界」，`realm=all` 仍映射为 `None`（不过滤，覆盖全部出口）。Stat 仍是原 15 个基础字段，`credit` 始终为数值（默认 `0.0`）不会变 null，插件的严格非空校验继续成立；`models[]` 的 `credit_sample_*` 采样字段插件照旧忽略。`_enrich_accounts_from_pool()` 仍只遍历 WorkBuddy 池 `app.POOL`，不会把 CodeArts / Raccoon 混进 `cn` 账号列表。
  - **`/accounts?realm=all`**：`Account.public()` 相对 v2.6.1 只**新增**三个字段：`refreshRevocationConfirmed`（v2.8.3，上游明确吊销会话的确认标记）、`creditGuardState` 与 `creditHeld`（v2.7.0 付费派发预检 / 积分预占状态，功能默认关闭时 `creditGuardState` 为 `normal`）；另把 `credits` 改为余额锁内快照。插件原有的读取字段全部原样保留；顶层 `accounts` / `storage` / `usable` 不变。自 **v1.4.1** 起插件对齐上游 `dashboard.html` 徽章语义渲染新增状态（均为无恢复时间的结构性状态，宽区间也显示）：`!apiKey && refreshRevocationConfirmed is True` → `会话已吊销，需重新授权`（取代该行的普通「凭证过期」，与上游 `revoked` 分支优先级一致）；`creditGuardState` 的 `stale` → `余额失效`、`blocked` → `暂停付费`（若已输出 `保留积分停单` 则跳过，同上游去重规则）、`existing_only` → `仅续聊`，`normal`/缺失/其他值不输出；`nonRenewable is True` 且 `!apiKey` 且未过期未吊销 → `不可续期`；`creditHeld` 只是预占数量提示，不单独成行。旧版 Hub 不带这些字段时输出与之前完全一致。插件不发送 `If-None-Match`，面板 ETag / gzip 缓存不会返回 304。
  - **`/codearts/accounts`**：`CodeArtsAccount.view()` 与 v2.6.1 **逐字节相同**；未配置 CodeArts 时仍返回 **503**。`disabled` / `needs_relogin` / `credits.remain` / 无时区 `until` 语义不变。
  - **`/raccoon/accounts`**：`RaccoonAccount.view()` 相对 v2.6.1 只**新增** `hourly_limit` / `hourly_used`（v2.7.9 滚动 1 小时调用预算，默认 `0` 关闭，插件不读取），其余字段不变；`mark_session_capped()` 同时置 `needs_relogin=True`，30 天会话到顶仍显示为「凭证过期，需重新登录」。未启用小浣熊出口时接口仍返回 **503**，插件的「出口未启用或暂不可用」提示照常工作。`session_capped` 在池中加载时也会并入 `needs_relogin`。
  - **小浣熊积分口径到 v2.8.7 仍未变（`rc` 继续只按 Token 出账）**：全仓检索确认 `finish_credit_sample` 仍只有 CodeArts 实现，Raccoon 无此结算函数，usage 行 `credit` 仍为 `0`。v2.7.4 起「CodeArts / 小浣熊带 ≈ 的积分」是按余额差值分摊的估算，由 `wb_credit_sync.py` 单独存进 SQLite `extra` 表（键 `credit_estimate:<sha256>`），**只在分页日志查询里以附加字段 `credit_estimate` 挂到行副本上**，既不写回 usage 行的 `credit`，也不进入 `/usage/analytics` 的 `credit` 聚合。因此插件的 `TOKEN_ONLY_CHANNELS = {"rc"}` 与「可用积分 / 账号剩余积分取 `credits.remain`」完全适用。
  - **`/updates` 与 `/updates/check`**：`/updates` 字段集不变（真机返回 `current_version` / `latest_version` / `latest_tag` 等）。`/updates/check` 在 v2.8.x 被列入 `BODYLESS_PANEL_POSTS`，分发器在解析路由前调用 `_discard_body()` 主动排空请求体，源码注释明确兼容面板按钮发来的 `{}` body，因此插件 `POST` 带 `json={}` 完全兼容。
  - **其余上游变更均在本插件不消费的层面**：Go 内核协议兼容（Responses / Messages / tools）、提示词双向脱敏、三布局看板与 14/17 列状态列拆分（纯前端 `dashboard.html`）、模型目录与 `/codex/models`、小浣熊 UA / 指纹与每日积分「只探测」调整、CodeArts 12 月福利模型下线与保活修复、国际版签到与 14017 自动激活、Go 调度与轻量结算锁等。它们改变的是推理请求路径或浏览器界面，不改变本插件消费的 5 个面板接口的 JSON 结构。
  - **真机验证（Hub v2.8.6 运维实例）**：实例 `/updates` 报告 `current_version=2.8.6`、最新 `v2.8.7`；小浣熊出口未启用（`/raccoon/accounts` 503）。直接驱动插件真实命令入口 `plugin.wb()` 实测：`/wb`（当日国内版，正常出 Token/积分/累计/可用积分/3 个账号/模型统计）、`/wb 1`（滚动 24 小时窗口，正确跨日并列出有消耗的已删除账号 `【已删除】`）、`/wb cn 7`（近 7 天区间模板，只出有消耗的已删除账号）、`/wb int`（当日 0 正常）、`/wb hw`（`可用积分：100` 与账号 `剩余 100 积分` 正常从独立接口继承）、`/wb rc`（正确追加「出口未启用或暂不可用」提示）、`/wb all`（单次 `realm=all` 查询；累计 Token 8,572,525,782 高于 `cn` 累计 7,725,707,579，实证全渠道并集包含其它出口的历史用量）。
  - 另注：上游已声明该项目进入**低频维护**状态，WorkBuddy 可能随时收紧访问方式，网关可用性不作保证。
- 支持平台：任意 AstrBot 平台适配器（已在 aiocqhttp / qq_official 上验证；telegram 等纯文本平台同理）。

### 附录：历史契约对照（v1.10.9 → v2.6.1）

> 以下为历次同步时的官方 tag 源码对照记录（v1.10.9 → v2.0.6 → v2.1.1 → … → v2.6.1），其中提到的真机观测为对应历史部署的当时结果。

- `/usage/analytics`：`_new_analytics_stat()`、`_get_usage_analytics()`、`compute_usage_analytics()`、`range_window()` 与 v1.10.9 **逐字节相同**；v1.7.12 → 2.0.6 期间 payload 结构（`summary.window` / `summary.all_time` / `accounts[]` / `models[]` / `keys[]`）与 Stat 的 15 个计数字段没有改动；`range=custom` 仍按 epoch 秒解释，`since=0` 仍视为「无下界」。
- `/accounts`：截至 v2.0.8 的 2.0.x 变更只在响应里**增加**字段 —— `Account.public()` 新增 `group` / `poolScope` / `hasDeviceToken`，`account_views()` 将 `poolScope` 规范化为 `text` / `media`（v2.0.2 的文体池分离）；顶层新增 `text_ready` / `media_ready`，`usable` 改为文本池就绪数（此前真机 2.0.6 部署未返回两个新增计数，仅有 `usable`；官方 tag 源码明确返回三者）。插件报表不使用 `usable` / `text_ready` / `media_ready` / `poolScope`，渲染字段（`cooldownFor` / `breakerFor` / `degradeFor` / `restrictedFor`（旧版）/ `accountBanned`（v2.1.0+）/ `modelCooldowns[].expiresAt|cappedAt` / `fails` / `failWindow` / `lastError` / `disabledModels` / 三种停单 / `tokenExpired` / `needRelogin` / `enabled` / `credits.remain`）除下述风控字段替换外均保留。
- `/codearts/accounts`：响应仍是 `{provider, accounts, stats, models, base_url}`；账号行仍是 `uid` / `credits.remain` / `disabled`（插件把 `disabled` 归一成 `enabled`）等，**没有 `realm`**，插件按独立接口补 `realm="codearts"`。`CodeArtsAccount.view()` 与 v1.10.9 逐字节相同；新增的 `manual_disabled` 仅用于内部状态及持久化，不出现在公开视图中，手动停用仍通过 `disabled` 表达。它的 `until` 是无时区字符串，插件不据此推算恢复时间。
- `/updates` / `/updates/check`：`_get_updates()`、`_route_update_check()` 及 `wb_updates` 的 `status()` / `check()` 与 v1.10.9 相同，插件消费的版本提示字段和手动检查契约不变。
- 鉴权未变：`POST /panel/login` 换 token，之后一律用 `X-Panel-Token` 头（本插件从 v1.0 起就这么发的）；`/panel/login` / `/panel/logout` 所在的 `_handle_panel()` 及 token 校验函数与 v1.10.9 相同，退出仍撤销 token 并返回 `{ok: true}`。
- 此前 v2.0.1～v2.0.8 的新增内容都在本插件不消费的层面：文体池分离与媒体（生图/生视频）能力、TLS 指纹（Go/uTLS）、设备 token、桌面端 chat 兼容头、Responses 历史合并、打包方式。媒体与 CodeArts 出口默认关闭；开启后产生的用量按普通 usage 行进入统计，模型名照常显示。
- v2.0.6 → v2.0.8 源码复核：v2.0.7 的会话粘滞键默认开启、v2.0.7 / v2.0.8 的 `x-anthropic-billing-header` / `x-anthropic-billing-hdr` 清洗修改请求派发与内容处理；面板 `X-Robots-Tag` 和账号表列固定仅涉及 HTML 响应头与样式，对插件无影响。上述 analytics 四个函数、账号视图及顶层计数、CodeArts 视图、更新与登录/退出契约均未变，无需调整插件校验。
- v2.0.8 → v2.1.1 本地官方 tag 源码逐函数复核：上述 analytics 四个函数、`account_views()`、`_get_accounts()`（含 `usable` / `text_ready` / `media_ready`）、`CodeArtsAccount.view()` / `_get_codearts_accounts()`、更新与登录/退出处理函数均未变；在插件消费的契约范围内，除以下封禁迁移外未发现其他破坏性变化。
- **v2.0.9**：TLS 出站默认 auto、桥生命周期及请求清洗范围调整属于请求路径；`/health`、`/settings`、`/panel/status` 新增脱敏 `outbound_tls` 状态，本插件（含探测工具）不调用这三个端点，不影响所消费的面板 JSON 契约。
- **v2.1.0**：`Account.public()` **移除 `restrictedFor`，改为 `accountBanned` + `bannedAt`**。403 / 11140 改为持久封禁，只能通过面板手动启用解除；`cooldownFor` / `inCooldown` 也不再包含旧风控截止时间。插件同时兼容两种字段：`accountBanned is True` 显示「已封禁，需手动启用」，在宽区间也显示；与 `enabled=False` 并存只显示更具体的封禁，与 `restrictedFor` 并存不显示旧风控恢复时间。未封禁时旧 Hub（v1.7.19～v2.0.8）的「上游风控限制，{time} 恢复」文案不变。`bannedAt` 是绝对 epoch 或 null，表示封禁发生时间，不是恢复期限，不渲染。批量治理、自动化页面拆分和导入任务变更不改变插件消费端点的其他契约。
- **v2.1.1**：每日活跃自动模型回退、桌面/网页共用候选序列、免费模型目录补全及 DSH 视觉声明修正属于自动任务、请求路径或看板配置，不改变本插件消费的面板 JSON 契约。本次仅做本地源码与离线测试验证，未声称已在 v2.1.1 真机验收。
- **v2.1.1 → v2.1.2**：本地官方 tag 逐函数核对，analytics 的 `_new_analytics_stat()` / `_get_usage_analytics()` / `compute_usage_analytics()`、`Account.public()` / `account_views()` / `_get_accounts()`（含三个就绪计数）、CodeArts 端点处理、更新检查与登录/退出均未变。`range_window()` 和 `CodeArtsAccount.view()` 仅改用 `wb_time` 时区封装：默认关闭时语义不变，开启北京时间选项后命名区间边界及格式化时间采用 UTC+8；插件发送 custom epoch 区间且不解析 CodeArts `until`，无需调整。未发现所消费 JSON 契约的其他破坏性变化。
- **CodeArts 积分（#866）**：`wb_codearts.py` 请求前采样累计 used，请求结束按差值结算，`wb_proxy.py` 写入 usage 行 `credit`；原 analytics Stat 链路已汇总该字段，所以插件恢复显示积分。并发采用账号级结算水位避免重复计费，单请求/模型归属可能受结算顺序影响；旧记录不回填。
- **v2.1.2 其他变化**：请求列表筛选、Key 日 token 限量、并发排队、`WB_SANITIZE_LOOSE_BILLING`、`WB_MSGSTAT_SHARDS` 等属于请求路径、统计实现或看板，不改变本插件消费的面板 JSON 契约。本次为本地源码及离线测试验证，未作 v2.1.2 真机验收。
- **v2.1.2 → v2.1.5**：本地官方 tag 逐函数核对，analytics 四个函数、`Account.public()` / `account_views()` / `_get_accounts()`（含 `usable` / `text_ready` / `media_ready`）、`CodeArtsAccount.view()` / 端点处理、更新检查与登录/退出处理均相同，插件消费的面板 JSON 契约未变。v2.1.3 是迁移版重建资产；v2.1.4 新增网页工具网关 `/v1/tools/*` 与外部账号 API（`account:auth` / `account:read` scope），修复 Responses 工具顺序并加速积分刷新；v2.1.5 将更新源与面板入口切到新仓库。新增接口不改变插件使用的端点与 `X-Panel-Token` 鉴权。`/updates` / `/updates/check` 无独立 repo 字段，`release_url` 可随更新源迁移，插件提示仅读取版本字段，不受影响；无需修改运行时代码。本次仅完成本地源码及离线测试验证，未作 v2.1.5 真机验收。
- **v2.1.5 → v2.2.1**：离线对照本地官方 tag 源码，`_new_analytics_stat()` / `_get_usage_analytics()` / `compute_usage_analytics()` / `range_window()`、`Account.public()` / `account_views()` / `_get_accounts()`（含 `usable` / `text_ready` / `media_ready`）、`CodeArtsAccount.view()` / `_get_codearts_accounts()`、`_get_updates()` / `_route_update_check()` 与 `wb_updates.status()` / `check()`、登录/退出所在的 `_handle_panel()` 均逐字节相同；无需修改插件解析或 Stat 校验。本次为源码及离线测试复核，未在 v2.2.1 真机验收。
- **v2.1.7 日志轮转**：活动 `usage.jsonl` 默认达到 8 MiB 后封存至 `usage.jsonl.segments/`，历史段保留并可后台压缩。analytics 的累计聚合与窗口扫描经 `_scan_usage_from()` / `_read_usage_rows()` → `_open_usage_or_file()` → `wb_usage_io.open_log()` → `_SegmentReader`，由 `_layout()` 拼接封存段及活动文件，支持跨段 seek 与 gzip 读取，并复用缓存、归档摘要及时间索引。因此在日志完整的正常轮转下，`/wb cn all`、`/wb cn month`、`/wb hw all` 均透明覆盖封存段，不会因轮转漏算。大历史区间在冷缓存、摘要失效或需扫描/解压时可能更慢，超过插件配置的 HTTP 超时会报查询失败，并非正常返回时静默遗漏封存段。
- **v2.2.0 音频接口与记账**：新增 `/v1/audio/speech`（TTS）和 `/v1/audio/transcriptions`（ASR），默认关闭，插件不调用这两个端点。开启后写入的 `kind=tts/asr` 音频用量行**会进入 `/usage/analytics`**，仍按 realm、时间窗口及终态规则聚合（`client_aborted` 不计入）；`_fold_usage_analytics()` 不按 kind 排除音频。`kind` 与 `cost_policy` 是既有原始流水字段，本次新增的是 `tts` / `asr` 与 `audio` 取值，二者不会透传为 Stat 字段。成功音频调用目前写入 `credit=0`、不提供 Token 数，聚合为 0 Token / 0 积分，并计入请求数及耗时；已记录的失败行计入错误数。analytics 仍生成既有的 15 个基础计数字段及派生值，插件严格数值校验不受影响，不需新增 kind/cost_policy 枚举或放宽校验。
- **v2.2.1 打包修复**：Docker、便携包和 OpenWrt 包补入 `wb_webgateway/`，便携更新源修正为 `niyouqianma/workbuddy2api-hub`。这些变更修复网关部署及便携更新，不改变本插件消费的端点与版本提示契约；插件无需代码调整。
- **v2.2.1 → v2.2.2**：离线对照本地官方 tag 源码，`_new_analytics_stat()` / `_get_usage_analytics()` / `compute_usage_analytics()` / `range_window()`、`Account.public()` / `account_views()`、`CodeArtsAccount.view()`、`_get_updates()` 与 `wb_updates.status()` 均未变，Stat 仍是原来的 15 个计数字段，插件无需改代码、未 bump 版本。v2.2.2 新增的 `/v1/balance-summary` 本插件不调用；其余条目（出站身份默认值、计费头宽松清洗、面板交互、TTS/ASR 返回值、Responses 回放、错误分类、网页工具台账、便携更新）属请求路径与看板。
- **v2.2.2 → v2.2.7**：analytics 的 `compute_usage_analytics()` / `range_window()` 未变；`models[].window` 与 `models[].all_time` 新增 `credit_sample_tokens` / `credit_sample_credits` / `credit_sample_requests` 三个统计字段（v2.2.7 的「按模型估算积分消耗」），插件按已知字段建 Stat、未知字段直接忽略，无需适配。`Account.public()` 新增 `balanceProtected` / `balanceUntil`（v2.2.4 的 429 余额保护），但该保护已并入 `_throttle_snapshot()` 的 `cooldownFor` 截止时间，插件照常显示为冷却。其余条目（控制台 10 页面重构、统一模型名、Claude 桌面直连、推理强度归一化、全量备份恢复、列宽）属请求路径与看板。
- **v2.2.7 → v2.3.5（无代码改动）**：下载官方 tag `v2.2.7` / `v2.3.5` 源码逐函数对照。`_new_analytics_stat()` / `_get_usage_analytics()` / `compute_usage_analytics()` / `range_window()` / `_analytics_scope()` / `row_matches_realm()` / `realm_scope()` / `_new_analytics_maps()` / `_feed_analytics()` / `_bump_analytics_models()` / `_analytics_row_values()` / `_finalize_analytics_stat()` / `_enrich_accounts_from_pool()` / `_scan_usage_analytics_window()` **逐字节相同**；`_fold_usage_analytics()` 唯一的改动是把「积分换算」采样条件抽成 `_model_credit_sample_tokens()`，写入的仍是 v2.2.7 新增的 `credit_sample_*` 字段，插件忽略未知字段，Stat 校验不变。`Account.public()` / `_throttle_snapshot()` / `account_views()` / `_get_accounts()` / `_get_codearts_accounts()` / `CodeArtsAccount.view()` / `overview()` / `_get_updates()` / `_route_update_check()` / `wb_updates.status()` / `/panel/login` 处理**均未变**。`Account.public()` 只**新增**字段：`accessTokenLeftSeconds` / `refreshRevoked` / `nonRenewable` / `authFailed401`（v2.3.3 的凭证诊断）与 `expiringSeconds` / `expiringWindowDays`（v2.3.5 的临期优先），插件不读取，渲染字段全部保留。
- **v2.3.4 面板 JSON 压缩**：`/usage/analytics`、`/accounts` 等 ≥2 KB 的响应在客户端声明 `Accept-Encoding: gzip` 时改为 gzip 传输（附 `Vary` 与 `-gzip` ETag）。插件用 aiohttp 默认的自动解压读取响应体，`max_response_bytes` 仍按解压后字节计，行为不变；插件不发条件请求，新增的 ETag / 304 协商不会触发（`_raise_for_status()` 里针对 304 的协议错误分支保持原样）。
- **本区间其余变更均在本插件不消费的层面**：v2.2.8 的 MCP 端点、图片去水印、文本嵌入（`kind="embedding"`，按普通 usage 行进入 analytics，模型名照常显示）、v2.3.0 的积分换算页与 Tailwind 样式层、v2.3.2 的 CodeArts 细粒度可用性（按「账号 × 模型」追踪，账号视图字段未变）与账号表重构、v2.3.3 的 11-128 抢救 / 模型 6004 降级链 / 入站 IP 黑名单、v2.3.4 的加载提速与运维面板、v2.3.5 的临期权重算法。这些都不改变插件消费的端点、字段或鉴权。
- **v2.3.5 → v2.4.4（本次同步，无代码改动）**：下载官方 tag `v2.3.5` / `v2.4.4` 源码对照。`_new_analytics_stat()` / `_get_usage_analytics()` / `compute_usage_analytics()` / `range_window()` **逐字节相同**，Stat 仍是原来那 15 个计数字段，`models[]` 的 `credit_sample_*` 照旧写入（插件忽略）。`account_views()` / `_get_accounts()` / `_get_codearts_accounts()` / `CodeArtsAccount.view()` / `_get_updates()` / `wb_updates.py` **均未变**。`Account.public()` 只**新增**一个字段 `reserveCreditsOverride`（v2.4.2 的单账号保留积分覆盖），插件不读取；`reserveBlocked` 由网关侧 `apply_reserve_credits()` 按覆盖值算好后下发，插件照常显示。
- **v2.4.4 → v2.6.1（本次同步，无代码改动）**：下载官方 tag `v2.4.4` / `v2.6.1` 源码逐函数对照。`_new_analytics_stat()` / `range_window()` / `row_matches_realm()` / `realm_scope()` / `_analytics_row_values()` / `_finalize_analytics_stat()` / `_enrich_accounts_from_pool()` / `account_views()` / `_get_accounts()` / `_get_codearts_accounts()` / `CodeArtsAccount.view()` / `_get_updates()` / `_route_update_check()` / `Account._throttle_snapshot()` **逐字节相同**。`/usage/analytics` 的载荷仍是 `{window, realm, usd_cny, summary{window,all_time}, accounts[], models[], keys[]}`，Stat 仍是那 15 个计数字段。
- **v2.6.0 换成 SQLite 主账本 + 小时/每日汇总，但没有改接口契约**：`compute_usage_analytics()` 改为把「统计设置快照」并入缓存键（`_analytics_scope()` 多一个 `stats` 参数），`_feed_analytics()` / `_bump_analytics_models()` 多一个计数参数（汇总桶一行代表 N 条），`_compute_usage_analytics_uncached()` 拆出 `_finish_analytics()`。这些只影响网关内部的取数与缓存，**返回的 JSON 结构、字段名、数值口径不变**。窗口精度也没有退化：`_analytics_window()` 优先用日桶/小时桶，但只在端点落在桶格点上时启用，闭窗口边界另有「整秒边沿账」（`_closed_window_edge_ok()`），否则回退整段扫描；插件的 `/wb 1`（滚动 24 小时，起点不在整点）与 `/wb 3/7/30`（本地零点）都按精确窗口取数。
- **v2.6.0 新增第四出口「小浣熊 / Raccoon」**（`realm="raccoon"`，默认关闭）：它有自己的账号池与 `/raccoon/accounts` 接口，**不出现在 `/accounts?realm=all` 里**，所以 `cn` / `int` 渠道的账号列表、余额合计、已删除判定都不受影响；`hw` 仍走 `/codearts/accounts`。由 `realm_scope("all")` 不做过滤，`raccoon` 一旦启用，其用量就会进入插件 `/wb all`（全渠道）的 Token 合计与模型列表——这与「全渠道」语义一致。v1.4.0 已按 `hw` 的方式接入 `/raccoon/accounts`，新增独立的 `/wb rc` 渠道。
- `Account.public()` 只**新增** `lastAuthError` / `lastAuthErrorAt`（v2.5.1 / v2.6.1 的 401 刷新诊断，插件不读取），渲染字段全部保留；`/accounts` 顶层仍是 `{accounts, storage, usable, text_ready, media_ready}`。`wb_updates.py` 仅把出站代理换成 `wb_socks5.build_opener()`，`status()` 字段不变。
- **本区间其余变更均在本插件不消费的层面**：v2.4.5 的跨出口模型翻译 / 图片格式转换 / CodeArts 5xx 透传 / 余额保护豁免免费模型、v2.5.0～v2.5.4 的小浣熊出口与其管理接口与签到错峰、v2.5.3 的 `usage.retention_days` 明细归档修剪（汇总另存 `usage.jsonl.pruned.gz`，analytics 仍覆盖）、v2.6.0 的实时 RPM/TPM 与面板改版、v2.6.1 的 SOCKS5 隧道与批量刷新节流。这些都不改变插件消费的端点、字段或 `X-Panel-Token` 鉴权。
- **v2.4.4 修的是一个严重启动回归（网关侧，非插件）**：v2.4.0 引入的 `wb_realm_fallback.py` / `wb_stats_alias.py` 在 `python -m wb_proxy`（Docker 默认入口）或 `python wb_proxy.py`（脚本 / 便携版）下会二次导入出空副本（`POOL = None`），导致**所有对话接口返回 503 no usable account**。v2.4.4 用 `sys.modules.setdefault("wb_proxy", sys.modules[__name__])` 加辅助模块的 `_existing_proxy()` 修好。**跑 v2.4.0～v2.4.3 且用上述两种方式启动的实例请升级到 v2.4.4**；v2.3.5 及更早没有这两个模块，不受影响。插件这边只会表现为查询报错，无法自行区分。
- **本区间其余变更均在本插件不消费的层面**：v2.3.6 的前端日志流 CPU 修复与国际版 `deepseek-v4.1-flash` 双模型宣告、v2.3.7 把实时 `/v3/config` 作为模型倍率唯一真相、v2.3.8 的 `agentic_search` 搜索后端与 API Key 模型准入勾选修复、v2.3.9 的面板改密 401 竞态与纯文本入口登录修复、v2.3.10 的远程模型目录开关 / `settings.json` 损坏修复 / TLS 桥 `CONNECT` 超时、v2.4.0 的只读端点 `POST /codearts/accounts/credits` 与 CodeArts 真实推理强度记录、v2.4.1 的国际版出站身份与 `X-Client-*` 头、v2.4.2 的流式 usage 帧与 `reserveCreditsOverride`、v2.4.3 的 TOML 表头识别与 CodeArts 随机 `state` 回调。这些都不改变插件消费的端点、字段或 `X-Panel-Token` 鉴权。
- **v2.2.4 CodeArts 认证自愈改变了失败表达**：401/403 改为强制刷新 + 原地重试，只有 `refresh_token` 被上游明确拒绝才置 `needs_relogin`（蛇形），并且**不再永久停用账号**。`CodeArtsAccount.view()` 因此新增 `needs_relogin`，此时 `disabled` 仍为 `false`。插件在 `fetch_codearts_accounts()` 里把它映射成状态渲染使用的 `needRelogin`，显示「凭证过期，需重新登录」（宽区间也显示，属结构性事实）；字段缺失或为 `false` 时行为不变。这是 v1.3.15 的唯一代码改动。
- **v2.2.2 归档段缓存修复**：`wb_usage_io.rotate()` 新增封存段后未失效归档目录缓存，Windows NTFS 同刻时间片下会导致冷重建时段遗漏；v2.2.2 在轮转后调用 `_invalidate_archives()` 修复。这是**上游侧**问题：跑 ≤v2.2.1 且已启用日志轮转的 Windows 实例，大历史区间可能少算，建议网关升级到 v2.2.2；插件本身无需适配。

## 许可与致谢

MIT，见 [LICENSE](LICENSE)。

接口契约与字段语义来自 [workbuddy2api-hub](https://github.com/niyouqianma/workbuddy2api-hub)（MIT）的源码分析；本项目仅消费其公开的管理接口，不包含其代码。

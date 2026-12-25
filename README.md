# astrbot-wbhub-plugin

AstrBot 插件：在聊天里发 `/wb` 查询 **WorkBuddy Hub** 用量报表（纯文本输出，不依赖文转图，不需要模型参与）。

当前版本：**v1.4.1** · 上游契约基线：WorkBuddy Hub **v2.8.7**（在 v2.8.6 真机实测通过）。

> 安装、配置、输出示例与状态词表、更新提示、多平台规则、兼容性契约 → **[brief.md](https://github.com/umeabc/astrbot-wbhub-plugin/blob/main/brief.md)**（仅仓库文档，不随 zip 打包）。
>
> 非官方插件；上游网关：[niyouqianma/workbuddy2api-hub](https://github.com/niyouqianma/workbuddy2api-hub)。

## 用法

```text
/wb               国内版当日（默认渠道 cn，默认区间当日）
/wb int           国际版；hw = CodeArts；rc（或 raccoon）= 商汤小浣熊
/wb 1             最近 24 小时（滚动窗口，跨两个日历日）
/wb 3             近 3 天（另有 0、7、30、week、month、all）
/wb cn all        国内版全部时间（注意：单独 /wb all 是全渠道当日）
/wb all           全渠道当日 Token（只统计 Token，无积分与账号明细）
/wb help          帮助说明；填错参数只回错误提示，不请求 Hub、不占冷却
```

### 渠道

| 渠道 | 范围 | 示例 |
| --- | --- | --- |
| `cn`（默认） | WorkBuddy 国内版 | `/wb cn`、`/wb 7` |
| `int` | WorkBuddy 国际版 | `/wb int week` |
| `hw` | CodeArts | `/wb hw 3` |
| `rc`（=`raccoon`） | 商汤小浣熊 | `/wb rc 1` |
| `all` | 全渠道 Token（`cn`+`int`+`hw`+`rc`） | `/wb all`、`/wb all all` |

### 区间参数

| 参数 | 统计区间 | 累计 Token / 余额 / 实时状态 |
| --- | --- | --- |
| 不填、`0` | 当日 00:00 起（`today` 等价） | 显示 |
| `1` | 最近 24 小时（now−24h → now） | 显示 |
| `3` / `7` / `30` | 近 N 天（含今天） | 不显示 |
| `week` / `month` | 本周一起 / 本月 1 日起 | 不显示 |
| `all`（跟在渠道后） | 全部时间（`/wb cn all`、`/wb all all`） | 不显示 |
| `help` | 参数帮助 | — |

- **等价写法**：五种渠道都支持上表区间；`/wb 0` 等同 `/wb cn 0`，`/wb 7` 等同 `/wb cn 7`。
- **渠道口径**：`hw` 显示消耗积分与余额；`rc` 只按 Token 出账但照常显示积分余额；`all` 只发一次 `realm=all` 查询汇总全部出口 Token，不含积分、余额或账号明细。
- **账号与状态**：账号只显示 ID 前 8 位（不显示昵称）；窗口内有消耗的已删除账号以 `【已删除】` 单独列出（0 消耗不显示）；异常账号附 `【状态】`，正常账号不附状态。词表、示例与宽/窄窗口差异见 [brief.md](https://github.com/umeabc/astrbot-wbhub-plugin/blob/main/brief.md#详细用法与输出说明)。
- **权限**：白名单、管理员绕过、私聊开关、查询间隔与分页由配置决定（见 brief.md「配置」）；`/wbdiag` 可查看权限判定，不受白名单限制。

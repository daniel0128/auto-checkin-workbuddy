# Auto-Checkin

每天凌晨自动领取 WorkBuddy 每日签到积分。

提供两种部署方式：

- **云端版（推荐）**：脚本和凭据存在一个私有腾讯文档里，WorkBuddy 云端定时任务每天读取并执行。电脑关机也能跑。
- **本地版**：脚本直接读本机凭据文件，用 Windows 计划任务或本地定时任务触发。

仓库里**不含任何真实凭据**。所有隐私项（token、uid、文档 ID）都由你自己填。

## 最快上手：让 WorkBuddy 帮你装

clone 之后不用自己读文档，把 `prompts/setup_prompt.md` 的全文复制给 WorkBuddy，它会读懂仓库、问你要哪种模式、把任务搭好并验证。

**你只需要做一件事：发送提示词前，先打开腾讯文档连接器。** 文档由它自己建，不用你手动操作。

想手动装，往下看。

---

## 工作原理

签到靠两个接口，都是 POST，body 为 `{}`：

| 用途 | 路径 |
| --- | --- |
| 查询当日状态 | `/v2/billing/meter/checkin-activity-status` |
| 领取当日积分 | `/v2/billing/meter/daily-checkin` |

必需请求头：`Authorization: Bearer <token>`、`X-User-Id`、`X-Domain`、`Content-Type: application/json`。

成功判定 `code === 0`。状态返回里 `today_checked_in` 是幂等依据——已签过就直接跳过，不重复领取。

凭据来源（Windows）：

```
%LOCALAPPDATA%\CodeBuddyExtension\Data\Public\auth\Tencent-Cloud.coding-copilot.info
```

这个文件里的 `auth.accessToken` 是明文 JWT，`account.uid` 是用户 ID，`auth.domain` 是签发域名。
同目录下的 `workbuddy-desktop.info` 里的 token 是加密信封，不能直接用。

---

## 云端版部署步骤

### 1. 建一个私有腾讯文档

用腾讯文档连接器的 `create_smartcanvas_by_mdx` 建一个**智能文档**：

```json
{"title": "签到脚本", "mdx": "初始化"}
```

`mdx` 只填 `初始化`，**不要传 `content_format`**。参数不对会让文档带上官方模板，模板里有 MDX 无法表示的 block，后面覆盖会直接失败。

新建文档默认私密，**不要**去改共享设置。记下返回的 `file_id` 和 `url`。

### 2. 填配置

```bash
cp config.example.json config.json
```

编辑 `config.json`：

```json
{
  "doc_id": "上一步拿到的 file_id",
  "auth_path": ""
}
```

`auth_path` 留空就用默认的本机凭据路径。

### 3. 发布脚本到文档

```bash
python sync_cloud_doc.py
```

这一步会读本机凭据、渲染 `cloud_checkin.py` 模板、base64 编码后写进文档，并读回校验。
输出 `status=updated` 即成功。首次发布时文档是空的，会直接写入。

> 为什么要 base64：直接把代码写进文档会触发腾讯 WAF 拦截。base64 是纯 ASCII，能无损写入和读回。

### 4. 建云端定时任务

在微信小程序或 App 的「定时任务」里新建任务：

- 频率：每天 00:00（或你想要的时间）
- **必须勾选腾讯文档连接器**，否则云端读不到文档
- 提示词：复制 `prompts/cloud_task_prompt.md` 的内容，把 `<YOUR_TENCENT_DOC_URL>` 换成你的文档链接

保存后先手动测试运行一次，确认输出正常。

### 5. 换 token（凭据过期时）

云端沙箱没有 WorkBuddy 登录身份，token 过期后必须手动更新：

1. 在电脑上重新登录 WorkBuddy
2. 运行 `python sync_cloud_doc.py`（或用 `prompts/update_token_prompt.md` 建一个手动触发的本地任务）
3. 输出 `status=updated` 即完成

**云端任务的提示词和频率都不用动**——这是把脚本放文档而不是塞进提示词的关键好处。

脚本每次运行都会顺带输出 `token_days_left`；剩余 ≤7 天会带 `warning:TOKEN_EXPIRING`，已过期带 `TOKEN_EXPIRED`。

---

## 本地版部署步骤

```bash
python checkin.py
```

直接读本机凭据、检查当日状态、未签则领取、写 JSONL 日志和 `state.json`。
输出 `status=skipped` 表示今天已签过。

用 Windows 计划任务每天触发即可：

```powershell
schtasks /Create /SC DAILY /TN "WorkBuddyCheckin" /ST 00:00 /TR "python D:\path\to\checkin.py"
```

可选环境变量（都有默认值）：

| 变量 | 默认值 |
| --- | --- |
| `WB_AUTH_PATH` | 本机凭据文件路径 |
| `WB_ENDPOINT` | `https://www.workbuddy.cn` |
| `WB_LOG_DIR` | `./logs` |
| `WB_STATE_PATH` | `./state.json` |
| `WB_MAX_ATTEMPTS` | `3` |
| `WB_BASE_INTERVAL` | `300`（秒） |
| `WB_BACKOFF` | `2` |
| `WB_LOG_RETENTION_DAYS` | `90` |

---

## 输出状态说明

| status | 含义 |
| --- | --- |
| `success` | 领取成功，`delta` 是本次获得的积分 |
| `skipped` | 今天已签过，未重复操作 |
| `suspect` | 领取接口返回成功，但积分没涨，需要人工确认 |
| `error` | 失败，`stage` 指出失败在哪一步 |

---

## 隐私与安全

- 仓库里的 `cloud_checkin.py` 凭据常量是空的，`config.json` 被 gitignore。**不要**把真实 token 提交到公开仓库。
- 腾讯文档默认私密即可，脚本不会去改共享权限。
- 脚本不打印 token，只打印签到结果和 token 剩余天数。
- 本地版只读凭据文件，不写回、不上传。

## 已知限制

- 云端版 token 过期必须手动更新，没有自动续期。自动 refresh 会让本机客户端同一 session 的 refresh token 作废，可能导致掉登录，所以不做。
- 接口是逆向出来的非公开接口，WorkBuddy 更新后可能失效。
- 只领每日签到。成长中心里的 Buddy 旅行、连登兑换、盲盒抽奖等未实现。

## License

MIT

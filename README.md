# Auto-Checkin

每天凌晨自动领取 WorkBuddy 每日签到积分。

| 部署方式 | 怎么跑 | 电脑关机时 |
| --- | --- | --- |
| **云端版（推荐）** | 脚本和凭据存在一个私有腾讯文档里，WorkBuddy 云端定时任务每天读取并执行 | 照常运行 |
| **本地版** | 脚本直接读本机凭据文件，由 WorkBuddy 本地定时任务每天触发 | 不运行 |

仓库里**不含任何真实凭据**。所有隐私项（token、uid、文档 ID）都由你自己填。

## 快速开始

**本地版**（电脑开机才跑，配置简单）

把这一句发给 WorkBuddy：

```
读当前目录下的 prompts/setup_prompt.md，按里面的步骤帮我把本地版部署起来。
```

**云端版**（推荐，电脑关机也能跑）

云端版要跨两个端配合，所以**两端的腾讯文档连接器都得先打开**，缺一个就卡住：

| 端 | 它负责什么 | 需要准备 |
| --- | --- | --- |
| **电脑端** | 建文档、把脚本和凭据发布进去 | WorkBuddy 桌面端 + 腾讯文档连接器 |
| **微信小程序** | 建云端定时任务，每天到点读文档执行 | WorkBuddy 微信小程序 + 腾讯文档连接器 |

> **建任务只能用微信小程序。** App 端新建定时任务无法勾选连接器，建出来的任务读不到文档——这是实测结论，别在 App 上试。

准备工作：

1. **电脑端**打开腾讯文档连接器：点输入框左下角的 **+** > **连接器**，开启「腾讯文档」。没连过的话按提示完成授权；也可以在左侧边栏 **专家·技能·连接器** > **连接器** 页签里点「腾讯文档」卡片右上方的 **+**。
2. **微信小程序**同样打开腾讯文档连接器。这个连接器是建云端任务时必须勾选的，不勾云端读不到文档——这是整条链路最常见的坑。

两端要连的都是**腾讯文档**（个人版，`docs.qq.com`），不是腾讯文档企业版。

两步都完成后，在**电脑端**把这一句发给 WorkBuddy：

```
读当前目录下的 prompts/setup_prompt.md，按里面的步骤帮我把云端版部署起来。
```

它会自己建文档、发布脚本、把云端任务要用的提示词整理好给你。你只需要在**微信小程序**里建任务：

1. 侧边栏确认模式是**云上**（Cloud / 云电脑），不是「电脑」
2. 自动化 → 右下角 **+** → 用**表单**新建（不要用对话创建）
3. 勾上腾讯文档连接器，粘贴它给的提示词，保存

提示词在电脑端对话的代码块里。电脑上直接开微信 PC 端的小程序粘贴最省事；要在手机上操作，就用手机微信里的 WorkBuddy 小程序通过多端协同打开电脑端那个对话，长按复制——小程序就是多端协同的客户端，不用另装 App。

两个都要，就把"本地版"换成"本地版和云端版"。

不用复制整个文件——WorkBuddy 会自己去读，然后把任务搭好并验证。

## 部署流程

两张图按「谁来做」分成左右两列：**左列是用户要动手的（橙色），右列是 Agent 自己完成的（蓝色）**，灰色是定时任务自动执行，不需要任何人参与。

用户节点前的图标表示在哪一端操作：**显示器 = 电脑端，手机 = 微信小程序**。**淡黄虚线框是异常 / 补救分支**。token 过期后的补救循环没有画进图里，见「token 过期了怎么办」。

> 图中的显示器 / 手机图标内嵌了 WorkBuddy 官方标识，版权归腾讯所有，此处仅用于区分操作端。

### 云端版

<img src="docs/flow-cloud.svg" width="700" alt="云端版部署流程：左列是用户步骤，右列是 Agent 步骤">

云端版用户要动手的有四处：clone 仓库并提供提示词、打开腾讯文档连接器、在小程序里建任务并粘贴提示词、`status=not_updated` 时重新登录。其余全是 Agent 完成。

`status=not_updated` 说明凭据没刷新（token 过期或换了账号）。重新登录后回到「发布脚本到文档」再跑一次 `sync_cloud_doc.py` 就行，任务里的提示词和频率都不用动。

### 本地版

<img src="docs/flow-local.svg" width="700" alt="本地版部署流程：左列是用户步骤，右列是 Agent 步骤">

本地版用户基本只做两件事：clone 仓库并提供提示词、`status=error` 时按错误信息排查。跑脚本、建任务、启用全由 Agent 完成；`status=error` 时 Agent 停下来把错误原样交给你，排查完再让它试跑一次。token 过期重新登录即可，凭据文件会自己刷新。

## 你需要准备什么

- Windows 电脑，已安装并登录 WorkBuddy 桌面端——凭据文件由它产生
- Python 3
- 云端版额外需要：腾讯文档连接器（电脑端和小程序端都要开）、**微信小程序**里的定时任务入口。App 端新建定时任务无法勾选连接器，不能用来建任务
- 本地版额外需要：WorkBuddy 客户端在任务触发时处于运行状态

## 选哪种方式

| | 云端版 | 本地版 |
| --- | --- | --- |
| 依赖电脑开机 | 否 | 是 |
| 配置复杂度 | 稍复杂（要建文档、发脚本、建任务） | 简单（跑一次 + 建一个本地任务） |
| token 过期 | 重新登录后跑一次发布脚本 | 重新登录即可 |
| 适合 | 想彻底托管、不管电脑开没开 | 电脑常年开机、想少配点东西 |

## 云端版部署步骤

### 1. 建一个私有腾讯文档

先确认腾讯文档连接器已开启（输入框左下角 **+** > **连接器**；没连过的话按提示完成授权）。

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

发布时它还会顺带做一次**长度自检**：`prompts/cloud_task_prompt.md` 第 2 步写了「长度约 N 字符」，云端 Agent 就靠这个数字判断 base64 到哪儿结束，没有分隔符可用。如果实际长度和写的数字偏差超过 10%，脚本会在 stderr 打印一行 `WARNING:`，同一份说明也进输出 JSON 的 `warnings` 字段。

**WARNING 是提醒，不是失败**——发布照常进行，退出码不变。常见原因是换了 token（JWT 长度会变）或改过 `cloud_checkin.py`。照 WARNING 里给的实际长度更新提示词第 2 步，重新发布一次即可。

### 4. 建云端定时任务

**在微信小程序里建，不要用 App。** App 端新建定时任务无法勾选连接器，建出来的任务读不到文档；小程序端可以勾选，这是实测结论。

小程序侧边栏确认模式是**云上**（Cloud / 云电脑）——电脑模式下的自动化页只用来接收电脑端任务的执行结果，建不了云端任务。然后自动化 → 右下角 **+** 新建任务，用**表单**创建（不要用对话创建——提示词是一段必须逐字保真的指令，对话创建会经过模型解析，必然被改写或压缩）：

- 频率：每天 00:00（或你想要的时间）
- **必须勾选腾讯文档连接器**，否则云端读不到文档
- 提示词：复制 `prompts/cloud_task_prompt.md` 的内容，把 `<YOUR_TENCENT_DOC_URL>` 换成你的文档链接

粘贴完先扫一眼两处：第 1 步的文档链接是否完整、第 3 步那行 `python3 -c "..."` 命令的内外层引号是否都在。

保存后先手动测试运行一次，确认输出正常。

### 5. 换 token

见下文「token 过期了怎么办」。脚本每次运行都会顺带输出 `token_days_left`，所以任务日志里能提前看到过期预警。

## 本地版部署步骤

### 1. 手动跑一次

```bash
python checkin.py
```

直接读本机凭据、检查当日状态、未签则领取、写 JSONL 日志和 `state.json`。
输出 `status=skipped` 表示今天已签过。

脚本不依赖当前工作目录：凭据从 `%LOCALAPPDATA%` 读，日志和 `state.json` 写在脚本所在目录。

### 2. 建 WorkBuddy 本地定时任务

本地版的产出是一个 **WorkBuddy 本地定时任务**——不是云端任务，也不用系统计划任务。由 WorkBuddy 创建，提示词用 `prompts/local_task_prompt.md` 的全文，一字不改。

任务配置：

| 项 | 值 |
| --- | --- |
| 频率 | 每天 00:01（或你想要的时间） |
| 运行目录 | 仓库所在目录 |
| 状态 | 建完先手动跑一次确认输出正常，再启用 |

脚本是幂等的——以服务端 `today_checked_in` 为准，任务重复触发不会重复领取。

> 本地任务依赖 WorkBuddy 客户端在运行、电脑处于开机状态。关机或休眠时不会跑，这是本地版的固有限制。

### 3. 可选环境变量

都有默认值，一般不用改：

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

## 怎么看运行结果

每次运行输出一行 JSON，看 `status` 字段：

| status | 含义 |
| --- | --- |
| `success` | 领取成功，`delta` 是本次获得的积分 |
| `skipped` | 今天已签过，未重复操作 |
| `suspect` | 领取接口返回成功，但积分没涨，需要人工确认 |
| `error` | 失败。云端版带 `stage` 指出失败阶段，本地版看 `message` |

云端版每次输出都带 `token_days_left`（token 剩余天数）。剩余 ≤7 天会带 `warning:TOKEN_EXPIRING`，已过期带 `TOKEN_EXPIRED`。

### 输出字段速查

两个版本的字段不完全一样：

| 字段                 | 何时出现                 | 含义                                 |
| ------------------ | -------------------- | ---------------------------------- |
| `delta`            | success / suspect    | 本次积分变化                             |
| `before` / `after` | success / suspect    | 领取前后的积分总额                          |
| `total_credits`    | skipped              | 当前积分总额                             |
| `streak_days`      | skipped；本地版的 success | 连续签到天数                             |
| `stage`            | error，**仅云端版**       | 失败阶段：`status` / `claim` / `verify` |
| `token_days_left`  | 云端版每次输出              | token 剩余天数                         |
| `warning`          | 云端版                  | `TOKEN_EXPIRING` / `TOKEN_EXPIRED` |
| `message`          | 本地版每次输出              | 人类可读的说明                            |
| `attempts`         | 本地版部分输出              | 接口实际尝试次数                           |

## token 过期了怎么办

云端沙箱没有 WorkBuddy 登录身份，token 过期后**必须手动更新**：

1. 在电脑上重新登录 WorkBuddy
2. 运行 `python sync_cloud_doc.py`（或用 `prompts/update_token_prompt.md` 建一个手动触发的本地任务）
3. 输出 `status=updated` 即完成

**云端任务的提示词和频率都不用动**——这是把脚本放文档而不是塞进提示词的关键好处。

本地版不用管：重新登录 WorkBuddy 后凭据文件就刷新了。

## 工作原理

### 整体架构

<img src="docs/architecture.svg" width="700" alt="整体架构图：电脑端 WorkBuddy、腾讯文档、云端 WorkBuddy 三者之间的两条链路">

**实线和虚线是两条不同的路**，这是整个设计的关键：

- **实线（脚本 + Token）**：电脑端 → 腾讯文档 → 云端。云端沙箱没有 WorkBuddy 登录身份，必须靠一份私有文档把凭据搬到它够得着的地方。脚本经 base64 编码后整段写入，绕开腾讯 WAF。
- **虚线（提示词）**：电脑端 → 云端，直接给。提示词是一段必须逐字保真的指令，不编码、不中转，就是一次粘贴。

两条路分开，才有了「换 token 不用动任务」的好处：token 过期时只需重跑 `sync_cloud_doc.py` 覆盖文档里的脚本，云端任务的提示词和频率一个字都不用改。反过来，提示词和频率是任务的固有配置，脚本只是它每天去取的内容。

### 接口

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

## 仓库结构

| 文件 | 作用 |
| --- | --- |
| `checkin.py` | 本地版脚本，直接读本机凭据 |
| `cloud_checkin.py` | 云端版模板，凭据常量留空，由 sync 脚本注入 |
| `sync_cloud_doc.py` | 渲染模板 → base64 → 写腾讯文档 → 读回校验 |
| `config.example.json` | 配置模板，复制成 `config.json` 后填 `doc_id` |
| `prompts/setup_prompt.md` | 部署引导提示词，发给 WorkBuddy |
| `prompts/cloud_task_prompt.md` | 云端定时任务用的提示词 |
| `prompts/local_task_prompt.md` | 本地定时任务用的提示词 |
| `prompts/update_token_prompt.md` | 手动换 token 任务用的提示词 |
| `docs/architecture.svg` | 整体架构图，「工作原理」章节引用 |
| `docs/flow-cloud.svg` / `docs/flow-local.svg` | 两张部署流程图，「部署流程」章节引用 |

## 常见问题

### 云端版

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| 建文档失败 / 连接器不可用 | 没开腾讯文档连接器 | 输入框左下角 **+** > **连接器**，开启「腾讯文档」并完成授权；电脑端和小程序端都要开 |
| `overwrite_page` 报 `code:400001` | 建文档时参数不对，文档带上了官方模板，里面有 MDX 表示不了的 block | 删掉这个文档重建：`mdx` 只填 `初始化`，**不要传** `content_format` |
| 云端任务读不到文档 | 建任务时没勾腾讯文档连接器 | 回小程序编辑任务，把连接器勾上 |
| App 上找不到连接器选项 | App 端新建定时任务不支持连接器 | 改用**微信小程序**建任务。App 只能看对话、复制文字 |
| 任务跑在电脑上、云端没执行 | 小程序侧边栏模式被切成了「电脑」 | 切回**云上**（Cloud / 云电脑）模式，重建任务 |
| 粘贴进去的提示词缺行或引号丢了 | 没整段长按复制，或保存前改过 | 重新整段复制，保存前扫一眼：第 1 步文档链接是否完整、第 3 步 `python3 -c "..."` 的内外层引号是否都在 |
| base64 被截断，脚本解码失败 | 提示词第 2 步写的长度描述和实际不符 | `sync_cloud_doc.py` 偏差超过 10% 会打印 `WARNING:` 并给出实际长度。照它改 `prompts/cloud_task_prompt.md` 第 2 步，再重新发布 |
| `sync_cloud_doc.py` 打印 `WARNING:` | base64 实际长度和提示词里写的差了 10% 以上 | **提醒不是失败**，发布照常进行、退出码不变。多半是换了 token 或改过 `cloud_checkin.py`；按 WARNING 给的实际长度更新提示词第 2 步 |
| `status=not_updated` | 本机凭据文件没刷新，token 不比文档里的新 | 重新登录 WorkBuddy，确认凭据文件更新后再跑；确实要强制覆盖就加 `--force` |
| `credential load failed` / PermissionError | 凭据文件被占用 | 等几秒重试；持续失败就检查 `auth_path` |

### 本地版

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| 任务到点没跑 | WorkBuddy 客户端没运行，或电脑关机/休眠 | 本地任务依赖客户端运行和电脑开机，这是本地版的固有限制。介意就上云端版 |
| `status=suspect` | 领取接口返回成功但积分没涨 | 去客户端人工确认。不要自动重试——脚本以服务端状态为准，重试也领不到 |
| `status=error` | 失败，本地版看 `message` 字段 | 按 `message` 排查；云端版对应字段是 `stage`（`status` / `claim` / `verify`） |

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

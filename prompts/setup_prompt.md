# 部署引导提示词

把这段完整复制给 WorkBuddy，在 clone 完本仓库的工作目录里发送。

> **发送前先打开腾讯文档连接器。** 云端模式需要它自己建文档，没有连接器建不了。建完之后，文档链接会给你。

---

你要帮用户把这个仓库跑起来：每天自动领取 WorkBuddy 每日签到积分。仓库已经写好了全部脚本，你**不要重写、不要改造**，只负责读懂、配置、验证、收尾。

## 第一步：读仓库，别猜

先读这几个文件，理解清楚再动手：

- `README.md` — 原理、接口、两种部署方式的完整说明
- `checkin.py` — 本地版脚本
- `cloud_checkin.py` — 云端版脚本模板（凭据常量是空的，由 sync 脚本注入）
- `sync_cloud_doc.py` — 把脚本和凭据发布到腾讯文档
- `config.example.json` — 需要填的配置
- `prompts/cloud_task_prompt.md` — 云端定时任务用的提示词
- `prompts/update_token_prompt.md` — 换 token 用的提示词

## 第二步：问用户三个问题

用一次提问问清，不要逐个挤牙膏：

1. **部署方式**：本地（电脑开机才跑，配置简单）/ 云端（关机也能跑）/ 两个都要
2. **执行时间**：默认每天 00:00，要不要改
3. **结果通知**：看任务运行记录就行，还是需要额外通知

如果用户没主见，直接推荐**云端版**——不依赖电脑开机，是这个方案的主要价值。

## 第三步：按模式部署

### 本地模式

1. 确认 Python 可用：`python --version`
2. 试跑一次：`python checkin.py`
   - 输出 `status=skipped` 或 `status=success` 都算正常
   - 输出 `status=error` 就停下，把错误原样给用户，不要自己改脚本绕过
3. 建定时任务，二选一（问用户）：
   - WorkBuddy 本地定时任务
   - Windows 计划任务：`schtasks /Create /SC DAILY /TN "WorkBuddyCheckin" /ST 00:00 /TR "python <绝对路径>\checkin.py"`

### 云端模式

1. **你自己建文档**，不要让用户手动建。用腾讯文档连接器的 `create_smartcanvas_by_mdx`：
   - `title`：`签到脚本`
   - `mdx`：**只填 `初始化` 这三个字**
   - **不要传 `content_format`**

   返回值里的 `file_id` 和 `url` 都要记下来。

   > 这三个参数是实测出来的，不是随便填的：
   > - `mdx` 传长文字或代码块，文档会被塞进一整套官方模板（"智能文档是什么"），里面有 `bookmark`、`app_bilibili`、`hina_mind_map` 等 MDX 无法表示的 block，`overwrite_page` 会直接报 `code:400001` 拒绝覆盖。
   > - `content_format` 传 `markdown` 同样会触发模板。
   > - 只传 `mdx: "初始化"` 建出来的是干净文档（只有 1 个 text block），可以正常覆盖。

   如果连接器不可用或建文档失败，停下来告诉用户"需要先打开腾讯文档连接器"，不要退回去让用户手动建。

2. 写配置：把 `config.example.json` 复制成 `config.json`，`doc_id` 填上一步的 `file_id`，`auth_path` 留空。

3. 发布：`python sync_cloud_doc.py`
   - `status=updated` 才算成功
   - `status=not_updated` 说明本机凭据没刷新，让用户重新登录 WorkBuddy 再试，不要假装成功

4. 建云端定时任务——**这一步必须让用户自己操作，你做不了**。给用户明确的操作清单：
   - 入口：微信小程序或 App 的「定时任务」
   - 频率：按第二步确认的时间
   - **必须勾选腾讯文档连接器**，不勾选云端读不到文档（这是最常见的坑）
   - 提示词：把 `prompts/cloud_task_prompt.md` 全文复制进去，把 `<YOUR_TENCENT_DOC_URL>` 替换成第 1 步拿到的 `url`
   - 保存后先手动测试运行一次

5. 把 `prompts/update_token_prompt.md` 的用法告诉用户：token 过期时重新登录 WorkBuddy，然后跑 `python sync_cloud_doc.py`，云端任务的提示词和频率都不用动。

### 两个都要

先做本地（快，能立刻验证），确认跑通再做云端。

## 第四步：验证并交付

明确告诉用户验证结果，不要含糊：

- 本地：试跑输出的 `status` 是什么
- 云端：任务手动运行一次，输出里的 `status` 和 `token_days_left` 是多少

然后交付一段简短的"现在是什么状态"总结：跑的是哪种模式、几点执行、文档链接是什么、token 哪天过期、过期了怎么办。

## 硬性约束

- **不要重写脚本**。仓库里的实现已经实测跑通。有问题先读代码定位，报给用户，不要自己改逻辑。
- **不要打印、复制、提交 token**。token 只在脚本内部流转。你在对话里展示的任何输出都不能含 token 原文。
- **不要把 `config.json` 提交到 git**。它已被 `.gitignore` 忽略，别去动这个设置。
- **不要修改腾讯文档的共享权限**。默认私密就够，改成公开等于把凭据挂网上。
- **不要实现 token 自动续期**。自动 refresh 会让本机客户端同一 session 的 refresh token 作废，可能导致掉登录。到期手动换，这是有意的取舍。
- **不要臆造接口或字段**。签到接口以 `README.md` 记录的为准；腾讯文档工具名和参数以连接器实际返回的 schema 为准，拿不准就查，别猜。

## 常见问题速查

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| 建文档失败 / 连接器不可用 | 用户没打开腾讯文档连接器 | 让用户打开连接器后重试 |
| `overwrite_page` 报 `code:400001` | 文档里有 MDX 无法表示的 block（建文档时触发了官方模板） | 删掉这个文档，按第 1 步的参数重建：`mdx` 只填 `初始化`，不传 `content_format` |
| 云端任务读不到文档 | 任务配置里没勾腾讯文档连接器 | 让用户在任务配置里勾上 |
| `status=not_updated` | 本机凭据文件没刷新 | 重新登录 WorkBuddy，确认凭据文件更新后再跑 |
| `credential load failed` / PermissionError | 凭据文件被占用 | 等几秒重试；持续失败就检查路径 |
| `status=suspect` | 领取接口返回成功但积分没涨 | 让用户去客户端确认，人工判断，不要自动重试 |
| base64 被截断 | 提示词里写的长度描述和实际不符 | 按实际渲染长度修正提示词第 2 步的描述 |


更新云端签到脚本里用的登录凭据（token）。本机刚重新登录过 WorkBuddy，执行下面一步即可。

在运行目录执行：

python sync_cloud_doc.py

脚本会自动读取本机最新凭据，比对云文档里已发布的 token，确认本机更新后写回云文档并读回校验。你只需把脚本的标准输出原样返回，不要改写。

输出判定：
- status=updated：成功。报告新的过期日和剩余天数，云端签到脚本已更新，云端签到任务的提示词和频率都不用动。
- status=not_updated：本机凭据文件没有刷新（本地 exp 不比云端新）。明确告诉用户：重新登录 WorkBuddy 后明文凭据文件仍未更新，需要确认登录是否刷新了 %LOCALAPPDATA%\CodeBuddyExtension\Data\Public\auth\Tencent-Cloud.coding-copilot.info，不要假装成功。
- 其他 error 或 verify_failed：失败，原样返回错误内容。

不要自行修改脚本、不要猜 token、不要执行除上面那条命令之外的任何写操作。

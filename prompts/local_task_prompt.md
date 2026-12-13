在运行目录执行：python checkin.py

把脚本的标准输出原样返回，不要改写。

输出判定：
- status=success：领取成功，报告 delta。
- status=skipped：今天已签过，无需操作。
- status=suspect：领取接口返回成功但积分没涨，提醒用户去客户端确认，不要自动重试。
- status=error：原样返回错误内容，不要自行修改脚本。

不要打印或复制凭据文件的内容。

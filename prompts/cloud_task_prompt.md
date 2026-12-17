从腾讯文档读取签到脚本并执行，不要做任何额外请求。

1. 用腾讯文档连接器读取这个文档：<YOUR_TENCENT_DOC_URL>
2. 正文里有一个 <Paragraph> 标签，里面是一整段 base64（只含字母、数字和 +/=）。提取 <Paragraph> 与 </Paragraph> 之间的全部内容，去掉首尾换行和空格后原样使用。不要按字符数截取，不要截断、不要改写中间任何字符。
3. 用下面命令解码并运行（把 B64 替换成第 2 步提取的 base64，注意保留单引号）：

python3 -c "import base64;open('/tmp/w.py','wb').write(base64.b64decode('B64'))" && python3 /tmp/w.py

4. 把最后的标准输出原样返回，不要改写、不要总结。
5. 如果输出里含 warning 字段（TOKEN_EXPIRING 或 TOKEN_EXPIRED），在返回结果最前面加一行醒目提醒："注意：签到凭据即将/已经过期，请重新登录 WorkBuddy 后让助手更新云文档。"

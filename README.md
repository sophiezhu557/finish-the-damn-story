# 写完。｜把一个小故事写完

> 写完一个口水小故事很伟大的。

一个通过 vibe coding 逐步打磨的写作练习助手。每天写 300 字，主线、细纲、人物设定、人物小传、世界观任选。完成大于完美。

**[打开网页版](https://sophiezhu557.github.io/finish-the-damn-story/)** · [发布到 GitHub Pages](PUBLISH.md) · [本地使用](#本地使用)

在线版通过 GitHub Pages 提供，打开链接即可开始写作。

## 能做什么

- 根据人类神话故事、历史故事、现代叙事，归纳了24 个极简故事模版，每个包含极简情节和起承转合；也可以不选模版自由创作。
- 故事集管理多个故事，模版在创建时选定；空故事名默认使用模版名。
- 五个写作分区，片段独立编辑、改名、字数统计、选择删除和回收站恢复。
- 每 15 秒自动保存，支持 Cmd/Ctrl+S、历史版本与整篇整理。
- GitHub 风格打卡：每天 300 字点亮，字数越多颜色越深；故事集统计合计，故事内统计单篇。
- 多种纯色与双色渐变主题，打卡配色随主题切换。
- 导出 Word / Markdown、导入 TXT / Markdown、完整 JSON 备份与恢复。

## 两种运行方式

| | 在线网页版 | 本地版 |
|---|---|---|
| 打开方式 | Pages 链接，浏览器直接使用 | 启动 Python 服务 |
| 内容存放 | 当前浏览器的网站存储 | `writing.sqlite3` |
| 是否上传故事 | 不上传，无云端同步 | 不上传，服务仅监听本机 |
| 迁移 | 导出完整 JSON 备份后导入另一版本 | 同左 |

网页版清理网站数据、换浏览器或使用隐私模式，可能无法保留原来的内容。更新网页不会主动清空数据；建议定期下载完整备份。恢复只允许在没有片段的资料库中执行。浏览器版适合直接体验，本地版适合长期保存。

模版插入细纲不计入每日字数；手写内容按超出片段历史最大长度的部分计数，删掉再加回不重复计数。标点计入，空白不计，每日按北京时间划分。提醒仅在页面保持打开时运行。

## 本地使用

Python 3.9+，无需第三方依赖。macOS 双击 `启动写完助手.command`；
也可运行：

```sh
python3 server.py --open
```

浏览器访问 `http://127.0.0.1:4318`。关闭运行终端停止服务。正文存于同目录的 `writing.sqlite3`，请保留它；该文件已加入 `.gitignore`，不应上传 GitHub。

其他端口：`WRITING_PORT=4319 python3 server.py --open`。
新资料库：`WRITING_DB=restored.sqlite3 python3 server.py --open`。

## 开发与验证

```sh
python3 -m unittest test_app.py
python3 scripts/build_pages.py
node --test web/browser-store.test.cjs
python3 -m http.server 4320 --bind 127.0.0.1
```

预览打开 `http://127.0.0.1:4320/docs/`。Node 18+ 仅用于网页版测试，运行网站无需 Node。

- `index.html`：本地版界面与交互，共用界面来源。
- `server.py`：SQLite、本地接口与故事模版。
- `web/`：网页版存储、导出和测试。
- `scripts/build_pages.py`：从源码生成 `docs/`，不读取私人数据库。
- `docs/`：可直接托管的静态网页版。
- `.github/workflows/pages.yml`：推送 main 后检查、构建和部署。

WPS 可以打开导出的 Word 文件；在 WPS 中修改不会自动同步回助手，可复制回片段或导入 TXT。项目不调用 AI API。

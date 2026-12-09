# 发布到 GitHub：从新仓库到在线体验

建议仓库名：`write-finish`。把“写完助手”目录中的**项目内容**作为仓库根目录，不要把整个“玩点”工作区上传。

## 最少操作：网页上传 + docs 发布

1. 在 GitHub 新建一个 Public 仓库（例如 `write-finish`）。
2. 上传项目文件，确保 `README.md`、`server.py` 和 `docs/` 直接位于仓库根目录。ZIP 请先解压，GitHub 不会把 ZIP 自动展开成网站。
3. 在仓库 **Settings → Pages → Build and deployment**，Source 选择 **Deploy from a branch**，Branch 选择 **main**，Folder 选择 **/docs**，点 Save。
4. 等待 Pages 发布完成，访问 Settings → Pages 显示的地址。通常形如 `https://你的用户名.github.io/write-finish/`。
5. 把 README 中 `[打开网页版](docs/)` 的目标替换为这个真实网址。在仓库首页 About 的齿轮中把相同地址填入 Website。

这种方式可直接使用已生成的 `docs/`，不需要 Python 后端。GitHub 网页上传可能略过隐藏文件；docs 发布不依赖 `.github/` 工作流。

## 持续开发：GitHub Actions 自动构建

如果通过 Git 推送完整项目（包含 `.github/`）：

1. Settings → Pages → Source 改成 **GitHub Actions**。
2. 推送 main；或在 Actions → Publish writing desk → Run workflow 手动运行。
3. 工作流先测试，再生成 docs，最终仅上传静态网页作为部署产物。

分支发布和 Actions 选一种。分支发布时修改源码后需先运行 `python3 scripts/build_pages.py` 并提交 docs；Actions 会自动生成。

## 数据

只上传源码与静态文件。不要上传 `writing.sqlite3`、个人 JSON 备份或个人写作截图。发布包使用文件白名单，不包含这些文件。

访客写作保存在自己的浏览器中，不存入 GitHub，也不会共享给其他访客。本地 SQLite 与网页版浏览器数据相互独立，可通过完整 JSON 备份迁移。

官方发布说明：https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site

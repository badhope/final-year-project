# Rubbish for Windows

原生 C#、WinUI 3 和 XAML 客户端。正式版连接 https://rubbish.argjiemi.cn/api/ 。网站、Windows 版与安卓版共用账号、云书单、稿件、审稿任务和服务器权限。注册在官网完成。

## 在电脑上使用

从[官网工具库](https://rubbish.argjiemi.cn/toolbox/rubbish-windows)下载 x64 MSI，打开后按当前用户安装。运行时已包含在包内。桌面版 0.1.0 的安装包未作 Authenticode 签名，可将下载文件的 SHA-256 与[官方 Release](https://github.com/badhope/rubbish/releases/tag/windows-v0.1.0) 中的校验文件比对。在系统「已安装的应用」中可以卸载。

- 按 Ctrl+K 检索文库，向下键进入结果。宽窗口并排显示列表和论文，窄窗口点作品进入阅读。Ctrl+Enter 单独打开当前论文，原件可以保存到本机。
- 用网站账号登录后，可创建云书单，将论文加入或移出书单。账号启用两步验证时，桌面端会继续要求验证码或恢复码。
- 投稿页面支持选择或拖入一个稿件文件、显示上传进度、保存及恢复网站草稿、提交与改稿。稿件已经创建时，重传附件继续使用原编号。创建结果不明确时，先到「我的投稿」核对。
- 审稿工作台从任务读取允许查看的稿件。宽窗口左侧看正文，右侧评分和写意见。待提交的评审自动保存为云草稿，也可以手动保存。桌面版目前覆盖查阅、书单、投稿和审稿；编辑配置和站点管理在网页版使用。

## 本地构建

在 Windows x64 上安装 .NET 10 SDK、Visual Studio 的 Windows SDK 10.0.26100 及 PowerShell 7。从本目录运行以下命令。

~~~powershell
dotnet run --project Rubbish.Desktop
dotnet run --project Rubbish.Checks
pwsh -File ./package.ps1
~~~

安装包与 SHA256SUMS.txt 位于 artifacts/。发布版本号来自 Rubbish.Desktop.csproj。为网站更新下载项时，将同一份 MSI 放入前端构建的 dist/assets/windows/，保留历史版本文件，再走仓库正常发布流程。

## 与网站后端联调

先用 Debug 配置构建 Rubbish.Checks。在仓库的 apps/backend 目录、已安装网站开发依赖的 Python 环境下运行以下命令。夹具启动仅绑定回环地址的测试服务，使用临时 SQLite 数据库和三个临时角色，覆盖稿件上传、双盲审稿与评分提交。

~~~powershell
$env:PYTHONPATH = (Get-Location).Path + ';' + (Join-Path (Get-Location) 'tests')
python -m pytest -q -p conftest ../windows/tests/desktop_site_test.py
~~~

需要对本地界面联调时，Debug 程序可读取 RUBBISH_WINDOWS_TEST_API，仅接受回环 HTTP /api/。正式安装包使用官网地址。

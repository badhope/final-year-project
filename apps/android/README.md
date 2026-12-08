# Rubbish 安卓阅读客户端

用 Kotlin 和 Jetpack Compose 编写，支持 Android 8.0（API 26）及以上版本。客户端连接 Rubbish 官网的 HTTPS API。

## 手机使用

打开文库可按标题、作者和摘要搜索，也可切换实证研究、荒诞写作和自由创作。点作品看作者和摘要，点「阅读正文」进入排版页。阅读页支持 Markdown 标题、表格、站内插图和 KaTeX 数学公式。遇到尚无在线排版的作品，可以打开官网详情。

在「我的」中使用期刊账号登录。密码登录支持用户名或邮箱，也支持已启用的两步验证与恢复码。注册、找回密码、论坛、投稿与审稿工作台使用系统浏览器打开官网，浏览器独立维护自己的登录状态。官网注册流程会展示当前版本的用户协议。

登录后可把作品加入本机书架。书架按账号保存作品编号、标题和署名，打开作品时重新向服务器请求详情与正文。配色默认松绿，另有靛蓝和石墨，明暗随系统。

## 开发与验证

在 Android Studio 中打开包含 settings.gradle 的目录。命令行构建需要 JDK 17、Android SDK Platform 35 和 Build Tools 35.0.0。项目内含 Gradle 8.11.1 Wrapper。

```powershell
.\gradlew.bat :app:testDebugUnitTest :app:lintDebug :app:assembleDebug
```

调试安装包位于 `app/build/outputs/apk/debug/app-debug.apk`。连接自用测试设备后，可运行 `.\gradlew.bat installDebug`。公开发行需要维护者自己的发布签名。

## 接口与本机数据

目录、详情、正文和站内插图均通过官网完成权限判断。登录令牌用 Android Keystore 管理的 AES-GCM 密钥加密保存。客户端按服务器约定轮换令牌，退出时撤销当前会话。个人资料的读取最多发三次 GET，依次使用 20、40、60 秒的超时预算。

正文排版使用 CommonMark 和随包提供的 KaTeX 0.19.1，数学字体随包分发。常规学术排版可直接在阅读页查看，外站图片和特殊网页排版可在官网打开。KaTeX 的许可文件位于 `app/src/main/assets/math/LICENSE`。

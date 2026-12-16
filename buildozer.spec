[app]

# 应用名称（手机上显示的名字）
title = 个人工具箱

# 包名：只能用小写字母、数字和下划线，数字不能开头
package.name = gerengongjuxiang

# 包域名：决定最终包名 org.example.gerengongjuxiang
package.domain = org.example

# 源码目录
source.dir = .

# 需要打包进 APK 的文件后缀（字体文件也一起打包）
source.include_exts = py,png,jpg,kv,atlas,otf,ttf

# 排除的目录（不需要打进 APK 的）
source.exclude_dirs = .github, bin, .buildozer, tests, venv

# 版本号
version = 0.1

# 依赖：kivy 界面库，pyjnius 用于调用安卓系统功能（打开 QQ、剪贴板等）
requirements = python3,kivy,pyjnius

# 屏幕方向
orientation = portrait

# 是否全屏
fullscreen = 0

# 联网查询手机号归属地需要网络权限；保存文件到 Download 需要存储权限（安卓 10 以下）
android.permissions = INTERNET, WRITE_EXTERNAL_STORAGE

# 自动同意安卓 SDK 许可（云端打包需要，否则会卡在等待输入）
android.accept_sdk_license = True

# 使用 python-for-android 的 develop 分支（默认 master 版本目前打包会失败）
p4a.branch = develop

# develop 分支需要安卓 API 36 和 NDK 29
android.api = 36
android.ndk = 29

[buildozer]

# 日志级别：2 = 打印完整命令输出，方便看报错
log_level = 2
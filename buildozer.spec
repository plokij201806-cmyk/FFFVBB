[app]
title = 个人工具箱
package.name = mytools
package.domain = org.mytools
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
version = 0.1
requirements = python3,kivy,pyjnius,android
orientation = portrait
fullscreen = 0

# 指定稳定的 build-tools 版本，避免自动下到 rc 预览版失败
android.build_tools_version = 35.0.0
android.skip_update = True

[buildozer]
log_level = 2
warn_on_root = 1

[android]
android.permissions = INTERNET
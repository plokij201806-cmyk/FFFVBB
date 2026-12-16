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

# 指定稳定版 build-tools，并跳过自动更新（防止去找不存在的 38.0.0rc1）
android.build_tools_version = 35.0.0
android.skip_update = True

# 自动接受安卓许可
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1

[android]
android.permissions = INTERNET
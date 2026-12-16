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

# 使用稳定版 build-tools，不再跳过更新，让前置步骤能装好并被找到
android.build_tools_version = 35.0.0
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1

[android]
android.permissions = INTERNET
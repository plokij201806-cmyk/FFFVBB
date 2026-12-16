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

android.sdk_path = /usr/local/lib/android/sdk
android.build_tools_version = 35.0.0
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1

[android]
android.permissions = INTERNET
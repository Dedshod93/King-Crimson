[app]
title = King Crimson
package.name = kingcrimson
package.domain = org.test
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
version = 0.1
requirements = python3,pygame,numpy
icon.filename = %(source.dir)s/icon.png
orientation = landscape
fullscreen = 1
android.api = 33
android.minapi = 21
android.build_tools_version = 34.0.0
android.archs = arm64-v8a

[buildozer]
log_level = 2
warn_on_root = 1

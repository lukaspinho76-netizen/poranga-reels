[app]
title = Poranga Reels
package.name = reels
package.domain = br.poranga
source.dir = .
source.include_exts = py,ttf
version = 1.0
requirements = python3,kivy,pillow,pyjnius
orientation = portrait
android.api = 34
android.minapi = 29
android.archs = arm64-v8a,armeabi-v7a
android.accept_sdk_license = True
android.enable_androidx = True
android.add_src = java
android.gradle_dependencies = androidx.media3:media3-transformer:1.4.1,androidx.media3:media3-effect:1.4.1,androidx.media3:media3-common:1.4.1

[buildozer]
log_level = 2

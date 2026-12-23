[app]
title = CryproExplorerApp_0.17
package.name = myapp
package.domain = org.test
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
version = 0.17
requirements = python3,kivy,certifi
android.permissions = INTERNET
android.extra_manifest_application_arguments = ./application-attributes.xml
osx.kivy_version = 2.2.0
fullscreen = 0
orientation = portrait
android.api = 36
android.ndk = 29
android.allow_backup = True
android.skip_update = True
p4a.branch = develop
ios.kivy_ios_url = https://github.com/kivy/kivy-ios
ios.kivy_ios_branch = master
ios.ios_deploy_url = https://github.com/phonegap/ios-deploy
ios.ios_deploy_branch = 1.12.2
ios.codesign.allowed = false
[buildozer]
log_level = 2
warn_on_root = 1


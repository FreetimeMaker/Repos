#!/usr/bin/env bash
set -euo pipefail
kind=$1 version=$2
if [[ $kind == deb ]]; then
    root=$(mktemp -d)
    trap 'rm -rf -- "$root"' EXIT
    chmod 755 "$root"
    install -d "$root/DEBIAN"
    sed "s/@VERSION@/$version/g" /recipe/debian/control > "$root/DEBIAN/control"
    install -Dm755 xmrigui.py "$root/usr/bin/xmrigui"
    install -Dm644 -t "$root/usr/bin" mining_tools.py miner_installer.py
    install -Dm644 xmrigui.png "$root/usr/share/icons/hicolor/256x256/apps/xmrigui.png"
    install -Dm644 xmrigui.desktop "$root/usr/share/applications/xmrigui.desktop"
    install -Dm644 LICENSE "$root/usr/share/doc/xmrigui/copyright"
    dpkg-deb --build --root-owner-group "$root" "/output/xmrigui_${version}_amd64.deb"
else
    root=$(mktemp -d)
    trap 'rm -rf -- "$root"' EXIT
    install -Dm644 -t "$root/SOURCES" xmrigui.py mining_tools.py miner_installer.py xmrigui.png xmrigui.desktop
    rpmbuild -bb --define "_topdir $root" --define "app_version $version" /recipe/xmrigui.spec
    cp "$root"/RPMS/*/*.rpm /output/
fi

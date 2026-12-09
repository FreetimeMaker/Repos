#!/usr/bin/env bash
set -euo pipefail
kind=$1 version=$2
root=$(mktemp -d)
trap 'rm -rf -- "$root"' EXIT
chmod 755 "$root"
if [[ $kind == deb ]]; then
    make stage DESTDIR="$root"
    install -d "$root/DEBIAN"
    sed "s/@VERSION@/$version/g" /recipe/debian/control > "$root/DEBIAN/control"
    install -Dm644 LICENSE "$root/usr/share/doc/license-gen/copyright"
    dpkg-deb --build --root-owner-group "$root" "/output/license-gen_${version}_all.deb"
else
    source="license-gen-$version"
    mkdir -p "$root/SOURCES" "$root/$source"
    cp -r Makefile LICENSE README.md license-gen.desktop license-gen.png license_gen.py license_gui.py templates "$root/$source/"
    tar -czf "$root/SOURCES/$source.tar.gz" -C "$root" "$source"
    rpmbuild -bb --define "_topdir $root" --define "app_version $version" /recipe/license-gen.spec
    cp "$root"/RPMS/*/*.rpm /output/
fi

Name:           xmrigui
Version:        %{app_version}
Release:        1%{?dist}
Summary:        XMRiGUI Application
License:        GPLv3
BuildArch:      x86_64
Source0:        xmrigui.py
Source1:        xmrigui.png
Source2:        xmrigui.desktop
Source3:        mining_tools.py
Source4:        miner_installer.py

Requires:       python3 >= 3.10
Requires:       python3-pyqt6

%description
GUI wrapper for XMRig.

%prep

%build

%install
mkdir -p %{buildroot}/usr/bin
mkdir -p %{buildroot}/usr/share/icons/hicolor/256x256/apps
mkdir -p %{buildroot}/usr/share/applications

install -m 644 %{_sourcedir}/miner_installer.py %{buildroot}/usr/bin/miner_installer.py
install -m 644 %{_sourcedir}/mining_tools.py %{buildroot}/usr/bin/mining_tools.py
install -m 755 %{_sourcedir}/xmrigui.py %{buildroot}/usr/bin/xmrigui
install -m 644 %{_sourcedir}/xmrigui.png %{buildroot}/usr/share/icons/hicolor/256x256/apps/xmrigui.png
install -m 644 %{_sourcedir}/xmrigui.desktop %{buildroot}/usr/share/applications/xmrigui.desktop

%files
/usr/bin/miner_installer.py
/usr/bin/mining_tools.py
/usr/bin/xmrigui
/usr/share/icons/hicolor/256x256/apps/xmrigui.png
/usr/share/applications/xmrigui.desktop

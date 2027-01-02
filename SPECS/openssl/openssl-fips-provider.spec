%global build_if %{photon_subrelease} >= 92

Summary:        FIPS Libraries for openssl
Name:           openssl-fips-provider
Version:        3.5.9
Release:        3%{?dist}
URL:            http://www.openssl.org
Group:          System Environment/Security
Vendor:         VMware, Inc.
Distribution:   Photon

Source0: http://www.openssl.org/source/openssl-%{version}.tar.gz

Source1: provider_fips.cnf

Source2: provider_base.cnf

Source3: license-openssl-fips-provider.txt
%include %{SOURCE3}

Source4: fips-jitterentropy-resolved.conf

BuildRequires: systemd-rpm-macros

Requires: bash
Requires: glibc
Requires: libgcc
Requires: openssl >= 3.5

%description
Fips library for enabling fips.

%prep
if grep -q "^Patch[0-9]*:" %{_specdir}/%{name}.spec; then
  echo "ERROR: Patches detected in the %{name} spec file" 1>&2
  exit 1
fi
%autosetup -n openssl-%{version}

%build
if [ %{_host} != %{_build} ]; then
#  export CROSS_COMPILE=%{_host}-
  export CC=%{_host}-gcc
  export AR=%{_host}-ar
  export AS=%{_host}-as
  export LD=%{_host}-ld
fi

export CFLAGS="%{optflags}"
export MACHINE=%{_arch}
./config \
  --prefix=%{_prefix} \
  --libdir=%{_libdir} \
  --openssldir=%{_sysconfdir}/ssl \
  --api=1.1.1 \
  --shared \
  --with-rand-seed=os,egd \
  enable-egd \
  enable-fips \
  -Wl,-z,noexecstack

%make_build

%install
make install_fips DESTDIR=%{buildroot} %{?_smp_mflags}

install -p -m 644 -D %{SOURCE1} %{buildroot}%{_sysconfdir}/ssl/$(basename %{SOURCE1})
install -p -m 644 -D %{SOURCE2} %{buildroot}%{_sysconfdir}/ssl/$(basename %{SOURCE2})
install -p -m 644 -D %{SOURCE4} %{buildroot}%{_unitdir}/systemd-resolved.service.d/50-fips-jitterentropy.conf

%post
# Enforce the FIPS indicators: Triple-DES encryption, DSA signing, RSA X9.31
# signing, SHA-1 in signature generation and short KMAC output fail.
OPENSSL_CONF=/dev/null openssl fipsinstall -out %{_sysconfdir}/ssl/fipsmodule.cnf -module %{_libdir}/ossl-modules/fips.so \
  -tdes_encrypt_disabled \
  -dsa_sign_disabled \
  -rsa_sign_x931_disabled \
  -signature_digest_check \
  -no_short_mac

# Enable provider_fips, provider_base and enable provider_default
sed -i '/^#.include \/etc\/ssl\/provider_fips.cnf/s/^#//g' %{_sysconfdir}/ssl/distro.cnf
sed -i '/^#.include \/etc\/ssl\/provider_base.cnf/s/^#//g' %{_sysconfdir}/ssl/distro.cnf
sed -i '/^#.include \/etc\/ssl\/provider_default.cnf/s/^#//g' %{_sysconfdir}/ssl/distro.cnf

%postun
# complete uninstall, not an upgrade
if [ "$1" = 0 ]; then
  rm -f %{_sysconfdir}/ssl/fipsmodule.cnf
  sed -i '/^.include \/etc\/ssl\/provider_fips.cnf/s/^/#/g' %{_sysconfdir}/ssl/distro.cnf
  sed -i '/^.include \/etc\/ssl\/provider_base.cnf/s/^/#/g' %{_sysconfdir}/ssl/distro.cnf
  # Always enable provider_default
  sed -i '/^#.include \/etc\/ssl\/provider_default.cnf/s/^#//g' %{_sysconfdir}/ssl/distro.cnf
  if [ -d /run/systemd/system ]; then
    systemctl daemon-reload || :
    systemctl try-restart systemd-resolved.service || :
  fi
fi

%posttrans
# systemd-resolved reads the drop-in, and OpenSSL its FIPS configuration, at start
if [ -d /run/systemd/system ]; then
  systemctl daemon-reload || :
  systemctl try-restart systemd-resolved.service || :
fi

%clean
rm -rf %{buildroot}/*

%files
%defattr(-,root,root)
%{_libdir}/ossl-modules/fips.so
%{_sysconfdir}/ssl/provider_fips.cnf
%{_sysconfdir}/ssl/provider_base.cnf
%exclude %{_sysconfdir}/ssl/fipsmodule.cnf
%dir %{_unitdir}/systemd-resolved.service.d
%{_unitdir}/systemd-resolved.service.d/50-fips-jitterentropy.conf

%changelog
* Sat Jan 02 2027 Daniel Casota <dcasota@gmail.com> 3.5.9-3
- fipsinstall: enforce the 3DES, DSA, X9.31, SHA-1 and short-MAC indicators
* Tue Dec 22 2026 Daniel Casota <dcasota@gmail.com> 3.5.9-2
- Let systemd-resolved reach jitterentropy through AF_ALG
* Wed Dec 16 2026 Srinidhi Rao <srinidhi.rao@broadcom.com> 3.5.9-1
- Upgrade OpenSSL FIPS provider to 3.5.9.
* Tue Oct 27 2026 Shreenidhi Shedi <shreenidhi.shedi@broadcom.com> 3.5.4-4
- Build for sr-92 and above
* Mon Oct 26 2026 Srinidhi Rao <srinidhi.rao@broadcom.com> 3.5.4-3
- Set random_provider as none to enable Jitterentropy in openssl.
* Wed Oct 07 2026 Srinidhi Rao <srinidhi.rao@broadcom.com> 3.5.4-2
- Set TLS Group config for default and fips providers.
* Sun Sep 27 2026 Srinidhi Rao <srinidhi.rao@broadcom.com> 3.5.4-1
- Upgrade OpenSSL FIPS provider to 3.5.4.
- Enable ML-KEM hybrid key agreement for TLSv1.3 in FIPS mode.
- Branch out openssl for Sub-release 93
* Wed Sep 02 2026 Shreenidhi Shedi <shreenidhi.shedi@broadcom.com> 3.1.2-7
- Bump release to keep version higher than 91
* Sat Aug 15 2026 Vamsi Krishna Brahmajosyula <vamsi-krishna.brahmajosyula@broadcom.com> 3.1.2-6
- Extend to build for 91 and above
* Wed Aug 12 2026 Srinidhi Rao <srinidhi.rao@broadcom.com> 3.1.2-5
- Release bump for openssl KTLS removal.
* Thu Jun 11 2026 Srinidhi Rao <srinidhi.rao@broadcom.com> 3.1.2-4
- Always enable default provider.
* Fri May 15 2026 Vamsi Krishna Brahmajosyula <vamsi-krishna.brahmajosyula@broadcom.com> 3.1.2-3
- Extended to build for subrelease 91 and above
* Wed Apr 08 2026 Srinidhi Rao <srinidhi.rao@broadcom.com> 3.1.2-2
- Release bump for openssl upgrade.
* Tue Jun 24 2025 Tapas Kundu <tapas.kundu@broadcom.com> 3.1.2-1
- Update OpenSSL Fips Provider to 3.1.2
* Wed Dec 11 2024 Vamsi Krishna Brahmajosyula <vamsi-krishna.brahmajosyula@broadcom.com> 3.0.8-7
- Release bump for SRP compliance
* Tue Nov 05 2024 Shreenidhi Shedi <shreenidhi.shedi@broadcom.com> 3.0.8-6
- Release bump for SRP compliance
* Thu Sep 19 2024 Shreenidhi Shedi <shreenidhi.shedi@broadcom.com> 3.0.8-5
- Fix requires for latest fips
- Build fips.so from source
* Wed Jul 24 2024 Shreenidhi Shedi <shreenidhi.shedi@broadcom.com> 3.0.8-4
- Move fips provider to spec of its own

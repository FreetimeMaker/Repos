# APT and YUM repositories

## Source recipes

Each package lives at `packages/<category>/<package>/package.json`. The recipe
records the upstream GitHub `repository`, the release `tag`, its full `commit`,
and the supported `formats` (`apt`, `yum`, or both). The tag must still resolve
to that commit. The hourly **Auto-update Linux package recipes** workflow
commits newer stable releases directly to `main` and dispatches both package
build workflows on `main`. It does not create pull requests or use force-push.
Branch rules must allow the Actions token to push to `main`. Only configure
trusted upstream repositories: new stable releases do not require a manual
review. You can also update both fields manually.

The build checks out the pinned source and runs the local `build.sh` inside a
network-disabled container. Each package directory owns its RPM `.spec` and
`debian/control`, alongside `package.json` for source and update settings.
This mirrors the per-package layout of Terra while keeping shared tooling for
both formats; it does not require `anda` or Rhai. Prebuilt GitHub release assets are not used.
The build job has read-only permissions and does not receive signing keys.
Only after all packages build successfully does a separate job verify their
architectures, sign metadata (and RPMs), and publish the complete package tree.
Keep all desired packages in the recipe catalog. An empty format is rejected
rather than replacing the published repository with an empty one.

## Shared signing configuration

Set these in **Settings → Secrets and variables → Actions** for both workflows:

| Kind | Name | Value |
| --- | --- | --- |
| Secret | `LINUX_GPG_PRIVATE_KEY` | ASCII-armored export of the dedicated repository secret key (`gpg --armor --export-secret-keys FINGERPRINT`), including the armor lines. |
| Secret | `LINUX_GPG_PASSPHRASE` | Key passphrase; omit only if the key is unprotected. |
| Variable | `LINUX_GPG_FINGERPRINT` | Full 40-hex-digit primary fingerprint of that certificate. |

Use an RSA signing-capable key (RSA 3072 or stronger) for APT and RPM client
compatibility. The key and passphrase are used in an isolated temporary GnuPG
home; only the public certificate is published. Never commit a private key.
Both workflows export binary `public.gpg` at the site root; YUM also exports
the same certificate in ASCII armor at `yum/x86_64/public.asc` for RPM/DNF.
Coordinate key rotation across both repositories and distribute the new
fingerprint and key to clients before switching signatures. Run both workflows
with the new key so neither format is left serving stale signatures.

## Publishing

Recipe or packaging changes trigger builds on `main`. Hourly runs skip when the
source recipes and signing fingerprint are unchanged; a manual run rebuilds.
The signing job pushes to `main` with `GITHUB_TOKEN`, so branch rules must allow
that push. GitHub Pages publishes the successful result at the existing URLs.
When changing packaging for a previously published version, bump the package
revision in the upstream package recipe so installed clients can upgrade.

## Client setup

After the first successful deployment, verify the downloaded public key's
fingerprint against the maintainer's independently published fingerprint
(e.g. inspect it with `gpg --show-keys --with-fingerprint FILE`).

**APT:** Install the verified `https://repo.free-time.me/public.gpg` as
`/etc/apt/keyrings/freetime-repository.gpg` (readable by APT), and add this to
`/etc/apt/sources.list.d/freetime-repository.list`:

```text
deb [arch=amd64 signed-by=/etc/apt/keyrings/freetime-repository.gpg] https://repo.free-time.me/apt/ stable main
```

Run `sudo apt update`. The signed `Release`, `InRelease`, and `Release.gpg`
are under `apt/dists/stable/`; the indexes under
`apt/dists/stable/main/binary-amd64/` authenticate DEBs in `apt/pool/main/`.

**DNF/YUM:** Add the following to `/etc/yum.repos.d/freetime-repository.repo`. Verify the
armored key's fingerprint before accepting any key import prompt.

```ini
[Freetime Repository]
name=Freetime Repository
baseurl=https://repo.free-time.me/yum/x86_64/
enabled=1
gpgcheck=1
repo_gpgcheck=1
gpgkey=https://repo.free-time.me/yum/x86_64/public.asc
```

Run `sudo dnf --refresh makecache`. DNF may prompt separately for the metadata
and package keys. The workflow re-signs each RPM, verifies its package
signature, then generates metadata from the signed RPMs in
`yum/x86_64/Packages/` and signs `yum/x86_64/repodata/repomd.xml` as
`repomd.xml.asc` in the same directory. Keep both checks enabled.

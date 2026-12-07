# Freetime WinGet source

GitHub Pages serves the static `Microsoft.PreIndexed.Package` source at `https://repo.free-time.me/winget`. No REST server or Cloudflare Worker is required. The source becomes usable after the first signed `source.msix` is published.

## Automatic publishing

The workflow builds Microsoft's index tool, increments the MSIX version, signs and verifies the index, and pushes `winget/source.msix` to `main`. The Pages workflow then publishes it with the manifests. The workflow's `GITHUB_TOKEN` must be allowed to push to `main`. Keep the certificate subject stable across releases to preserve the source identity.

## Build manually

On Windows, use Microsoft's [IndexCreationTool](https://github.com/microsoft/winget-cli/tree/master/src/IndexCreationTool) built from the WinGet CLI source, and a Windows SDK with `makeappx.exe` and `signtool.exe`. Install a code-signing certificate with its private key in `Cert:\CurrentUser\My`; its signing chain must be trusted on the build machine and on clients. Do not commit the private key.

Run `winget/build-source.ps1` with the paths to `IndexCreationTool.exe` and `signtool.exe` (`-IndexCreationTool` and `-SignTool`), the certificate's `-CertificateThumbprint`, and a four-part `-Version` such as `1.0.0.0`. The script builds, signs, and verifies `winget/source.msix`.

For each catalog update, keep the same certificate subject and increase the MSIX version. Commit the updated manifests and signed `winget/source.msix` together. The existing Pages workflow publishes the MSIX and its referenced YAML files at their original paths. Until the first signed index is committed, Pages publishes only the YAML manifests.

## Add the source

After Pages has published the signed package, run in elevated PowerShell:

```powershell
winget source add --name Freetime --arg https://repo.free-time.me/winget --type Microsoft.PreIndexed.Package
winget search XMRiGUI --source Freetime
winget show --id FreetimeMaker.XMRiGUI --exact --source Freetime
winget install --id FreetimeMaker.XMRiGUI --exact --source Freetime --interactive
```

If you use a private signing CA, distribute its trust chain through your normal trusted channels before adding the source. The upstream XMRiGUI installer is unsigned; the source signs the catalog, not the installer.

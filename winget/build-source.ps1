#Requires -Version 5.1
[CmdletBinding()]
param(
    [Parameter(Mandatory)] [string] $IndexCreationTool,
    [Parameter(Mandatory)] [string] $SignTool,
    [Parameter(Mandatory)] [ValidatePattern('^[A-Fa-f0-9]{40}$')] [string] $CertificateThumbprint,
    [Parameter(Mandatory)] [version] $Version
)

$ErrorActionPreference = 'Stop'
if (
    $Version.Revision -lt 0 -or $Version.Major -lt 1 -or
    $Version.Major -gt 65535 -or $Version.Minor -gt 65535 -or
    $Version.Build -gt 65535 -or $Version.Revision -gt 65535
) {
    throw 'Use a four-part MSIX version, for example 1.0.0.0.'
}
$IndexCreationTool = (Resolve-Path -LiteralPath $IndexCreationTool).Path
$SignTool = (Resolve-Path -LiteralPath $SignTool).Path
$certificate = Get-Item -LiteralPath "Cert:\CurrentUser\My\$CertificateThumbprint"
if (-not $certificate.HasPrivateKey) {
    throw 'The signing certificate has no private key.'
}
$publisher = [System.Security.SecurityElement]::Escape($certificate.Subject)
$root = Join-Path ([System.IO.Path]::GetTempPath()) (
    [guid]::NewGuid().ToString()
)
$inputDir = Join-Path $root 'input'
$outputDir = Join-Path $root 'output'
$xmlPath = Join-Path $root 'AppxManifest.xml'
$configPath = Join-Path $root 'source.json'
$utf8 = New-Object System.Text.UTF8Encoding($false)

try {
    New-Item -ItemType Directory -Path $inputDir | Out-Null
    Copy-Item -LiteralPath (
        Join-Path $PSScriptRoot 'manifests'
    ) -Destination $inputDir -Recurse
    # Keep the index's manifest bytes identical to the files served by GitHub Pages.
    foreach (
        $file in Get-ChildItem -LiteralPath $inputDir -Recurse -File -Filter '*.yaml'
    ) {
        $text = [System.IO.File]::ReadAllText($file.FullName).Replace(
            "`r`n",
            "`n"
        )
        [System.IO.File]::WriteAllText( $file.FullName, $text, $utf8 )
    }
    $manifest = @"
<?xml version="1.0" encoding="utf-8"?>
<Package xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10"
         xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10"
         xmlns:uap3="http://schemas.microsoft.com/appx/manifest/uap/windows10/3"
         IgnorableNamespaces="uap uap3">
  <Identity Name="FreetimeMaker.WinGet.Source" ProcessorArchitecture="neutral" Publisher="$publisher" Version="$Version" />
  <Properties>
    <DisplayName>Freetime WinGet Source</DisplayName>
    <PublisherDisplayName>Freetime Maker</PublisherDisplayName>
    <Logo>Assets\StoreLogo.png</Logo>
  </Properties>
  <Dependencies>
    <TargetDeviceFamily Name="Windows.Universal" MinVersion="10.0.17763.0" MaxVersionTested="10.0.19041.0" />
  </Dependencies>
  <Applications>
    <Application Id="SourceData">
      <uap:VisualElements DisplayName="Freetime WinGet Source" Description="Freetime WinGet Source"
                          Square150x150Logo="Assets\Logo.png" Square44x44Logo="Assets\SmallLogo.png"
                          BackgroundColor="transparent" AppListEntry="none" />
      <Extensions>
        <uap3:Extension Category="windows.appExtension">
          <uap3:AppExtension Name="com.microsoft.winget.source" Id="IndexDB" DisplayName="Freetime WinGet Source" PublicFolder="Public" />
        </uap3:Extension>
      </Extensions>
    </Application>
  </Applications>
  <Resources><Resource Language="und" /></Resources>
</Package>
"@
    [System.IO.File]::WriteAllText( $xmlPath, $manifest, $utf8 )
    $config = @{
        AppxManifest = $xmlPath
        WorkingDirectory = $outputDir
        LocalManifests = @($inputDir)
    }
        | ConvertTo-Json
    [System.IO.File]::WriteAllText( $configPath, $config, $utf8 )

    & $IndexCreationTool -f $configPath
    if ($LASTEXITCODE -ne 0) {
        throw 'IndexCreationTool failed.'
    }
    $source = Join-Path $outputDir 'source.msix'
    & $SignTool sign / fd SHA256 / sha1 $CertificateThumbprint / tr https:/ / timestamp.digicert.com / td SHA256 $source
    if ($LASTEXITCODE -ne 0) {
        throw 'Signing source.msix failed.'
    }
    & $SignTool verify / pa $source
    if ($LASTEXITCODE -ne 0) {
        throw 'Signature verification failed.'
    }
    Copy-Item -LiteralPath $source -Destination (
        Join-Path $PSScriptRoot 'source.msix'
    ) -Force
} finally {
    if (Test-Path -LiteralPath $root) {
        Remove-Item -LiteralPath $root -Recurse -Force
    }
}

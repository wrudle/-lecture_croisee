$ErrorActionPreference = 'Stop'

$sourceDir = $PSScriptRoot
$installDir = Join-Path $env:LOCALAPPDATA 'LectureCroisee\OCR'
$files = @('ocr-clic-droit.ps1', 'ocr-clic-droit.bat')

$entries = @(
    @{ Extension = '.pdf'; Mode = 'pdf'; Label = 'OCR : ajouter une couche texte (copie -ocr.pdf)' },
    @{ Extension = '.jpg'; Mode = 'image'; Label = 'OCR : créer le fichier texte (.txt)' },
    @{ Extension = '.jpeg'; Mode = 'image'; Label = 'OCR : créer le fichier texte (.txt)' },
    @{ Extension = '.png'; Mode = 'image'; Label = 'OCR : créer le fichier texte (.txt)' },
    @{ Extension = '.tif'; Mode = 'image'; Label = 'OCR : créer le fichier texte (.txt)' },
    @{ Extension = '.tiff'; Mode = 'image'; Label = 'OCR : créer le fichier texte (.txt)' },
    @{ Extension = '.bmp'; Mode = 'image'; Label = 'OCR : créer le fichier texte (.txt)' }
)

try {
    foreach ($file in $files) {
        $sourceFile = Join-Path $sourceDir $file
        if (-not (Test-Path -LiteralPath $sourceFile -PathType Leaf)) {
            throw "Fichier du pack introuvable : $sourceFile"
        }
    }

    New-Item -ItemType Directory -Path $installDir -Force | Out-Null
    foreach ($file in $files) {
        Copy-Item -LiteralPath (Join-Path $sourceDir $file) -Destination $installDir -Force
    }

    $launcher = Join-Path $installDir 'ocr-clic-droit.bat'
    $cmd = $env:ComSpec
    if (-not $cmd) {
        $cmd = Join-Path $env:SystemRoot 'System32\cmd.exe'
    }

    foreach ($entry in $entries) {
        $keyPath = "Software\Classes\SystemFileAssociations\$($entry.Extension)\shell\LectureCroisee.OCR"
        $key = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey($keyPath)
        if ($null -eq $key) {
            throw "Impossible d'ouvrir la clé de registre : $keyPath"
        }

        try {
            $key.SetValue('', $entry.Label, [Microsoft.Win32.RegistryValueKind]::String)
            $commandKey = $key.CreateSubKey('command')
            try {
                # Le double quoting est nécessaire pour les chemins avec espaces.
                # Forme produite : "cmd.exe" /c ""C:\chemin\ocr-clic-droit.bat" pdf "%1""
                $command = '"' + $cmd + '" /c ""' + $launcher + '" ' + $entry.Mode + ' "%1""'
                $commandKey.SetValue('', $command, [Microsoft.Win32.RegistryValueKind]::String)
            }
            finally {
                if ($null -ne $commandKey) { $commandKey.Dispose() }
            }
        }
        finally {
            $key.Dispose()
        }
    }

    Write-Host 'Installation terminée.'
    Write-Host "Scripts copiés dans : $installDir"
    Write-Host "Les menus OCR sont maintenant disponibles dans le clic droit de l'utilisateur courant."
    Write-Host "Aucun droit administrateur n'a été demandé."
    exit 0
}
catch {
    Write-Host ''
    [Console]::Error.WriteLine("ERREUR D'INSTALLATION : $($_.Exception.Message)")
    [Console]::Error.WriteLine('Vous pouvez lancer le désinstallateur pour retirer les menus déjà créés.')
    exit 1
}

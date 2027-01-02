$ErrorActionPreference = 'Stop'

$installDir = Join-Path $env:LOCALAPPDATA 'LectureCroisee\OCR'
$extensions = @('.pdf', '.jpg', '.jpeg', '.png', '.tif', '.tiff', '.bmp')

try {
    foreach ($extension in $extensions) {
        $shellPath = "Software\Classes\SystemFileAssociations\$extension\shell"
        $shellKey = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey($shellPath, $true)
        if ($null -ne $shellKey) {
            try {
                $shellKey.DeleteSubKeyTree('LectureCroisee.OCR', $false)
            }
            finally {
                $shellKey.Dispose()
            }
        }
    }

    if (Test-Path -LiteralPath $installDir -PathType Container) {
        Remove-Item -LiteralPath $installDir -Recurse -Force
    }

    Write-Host 'Désinstallation terminée.'
    Write-Host 'Les menus OCR et leurs copies installées ont été retirés.'
    Write-Host 'Le pack source, les PDF et les fichiers TXT produits sont conservés.'
    exit 0
}
catch {
    Write-Host ''
    [Console]::Error.WriteLine("ERREUR DE DÉSINSTALLATION : $($_.Exception.Message)")
    exit 1
}

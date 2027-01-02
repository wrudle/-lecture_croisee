[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('Pdf', 'Image')]
    [string]$Mode,

    [Parameter(Mandatory = $true)]
    [string]$InputPath
)

$ErrorActionPreference = 'Stop'

# Langue Tesseract utilisée pour les deux commandes. Exemple : 'fra+eng'.
$language = 'fra'

function Find-Executable {
    param(
        [Parameter(Mandatory = $true)][string]$Name,
        [Parameter(Mandatory = $true)][string[]]$Candidates
    )

    $command = Get-Command $Name -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($null -ne $command -and $command.Source) {
        return $command.Source
    }

    foreach ($candidate in $Candidates) {
        if ($candidate -and (Test-Path -LiteralPath $candidate -PathType Leaf)) {
            return $candidate
        }
    }

    return $null
}

try {
    $source = [System.IO.Path]::GetFullPath($InputPath)
    if (-not (Test-Path -LiteralPath $source -PathType Leaf)) {
        throw "Fichier introuvable : $source"
    }

    $programFiles = [Environment]::GetEnvironmentVariable('ProgramFiles')
    $programFilesX86 = [Environment]::GetEnvironmentVariable('ProgramFiles(x86)')

    # Complète le PATH pour les installations uv, WinGet et Tesseract courantes.
    $pathEntries = @(
        (Join-Path $env:USERPROFILE '.local\bin'),
        (Join-Path $env:LOCALAPPDATA 'Microsoft\WinGet\Links')
    )
    foreach ($root in @($programFiles, $programFilesX86)) {
        if ($root) {
            $pathEntries += Join-Path $root 'Tesseract-OCR'
        }
    }
    $env:PATH = (($pathEntries | Where-Object { $_ }) + @($env:PATH)) -join ';'

    # Ajoute le Ghostscript 64 bits installé dans son dossier Windows courant.
    if ($programFiles) {
        $gsRoot = Join-Path $programFiles 'gs'
        if (Test-Path -LiteralPath $gsRoot -PathType Container) {
            $gsBins = @(
                Get-ChildItem -LiteralPath $gsRoot -Directory -ErrorAction SilentlyContinue |
                    ForEach-Object { Join-Path $_.FullName 'bin' } |
                    Where-Object { Test-Path -LiteralPath (Join-Path $_ 'gswin64c.exe') -PathType Leaf } |
                    Sort-Object -Descending
            )
            if ($gsBins.Count -gt 0) {
                $env:PATH = ($gsBins + @($env:PATH)) -join ';'
            }
        }
    }

    $directory = [System.IO.Path]::GetDirectoryName($source)
    $baseName = [System.IO.Path]::GetFileNameWithoutExtension($source)
    $extension = [System.IO.Path]::GetExtension($source).ToLowerInvariant()

    if ($Mode -eq 'Pdf') {
        if ($extension -ne '.pdf') {
            throw 'Ce menu est réservé aux fichiers PDF.'
        }

        $ocrCandidates = @(
            (Join-Path $env:USERPROFILE '.local\bin\ocrmypdf.exe'),
            (Join-Path $env:LOCALAPPDATA 'Microsoft\WinGet\Links\ocrmypdf.exe')
        )
        $ocrPdf = Find-Executable -Name 'ocrmypdf' -Candidates $ocrCandidates
        if (-not $ocrPdf) {
            throw 'OCRmyPDF est introuvable. Dans un nouveau terminal, lancez : uv tool install ocrmypdf'
        }

        $output = Join-Path $directory ($baseName + '-ocr.pdf')
        $counter = 2
        while (Test-Path -LiteralPath $output) {
            $output = Join-Path $directory ($baseName + '-ocr-' + $counter + '.pdf')
            $counter++
        }

        Write-Host 'OCR du PDF en cours...'
        Write-Host "Source      : $source"
        Write-Host "Destination : $output"
        Write-Host ''

        & $ocrPdf '-l' $language '--skip-text' '--output-type' 'pdf' $source $output
        $code = $LASTEXITCODE
        if ($code -ne 0) {
            throw "OCRmyPDF a échoué avec le code $code. Vérifiez Ghostscript, Tesseract et la langue fra."
        }
        if (-not (Test-Path -LiteralPath $output -PathType Leaf)) {
            throw 'OCRmyPDF a terminé sans créer le PDF de sortie.'
        }

        Write-Host ''
        Write-Host "PDF avec couche texte créé : $output"
        Write-Host 'Le PDF original est conservé. Pensez à relire le texte OCR.'
        exit 0
    }

    $imageExtensions = @('.jpg', '.jpeg', '.png', '.tif', '.tiff', '.bmp')
    if ($imageExtensions -notcontains $extension) {
        throw "Format image non pris en charge : $extension"
    }

    $tesseractCandidates = @()
    foreach ($root in @($programFiles, $programFilesX86)) {
        if ($root) {
            $tesseractCandidates += Join-Path $root 'Tesseract-OCR\tesseract.exe'
        }
    }
    $tesseract = Find-Executable -Name 'tesseract' -Candidates $tesseractCandidates
    if (-not $tesseract) {
        throw 'Tesseract est introuvable. Installez Tesseract OCR 64 bits avec la langue française.'
    }

    $output = Join-Path $directory ($baseName + '.txt')
    if (Test-Path -LiteralPath $output) {
        throw "Le fichier texte existe déjà : $output`nAucun fichier n'a été écrasé. Renommez ou déplacez le fichier existant, puis relancez."
    }

    # Tesseract écrit d'abord dans un fichier temporaire, puis le .txt final est déplacé.
    $tempBase = Join-Path $directory ('.ocr-' + [Guid]::NewGuid().ToString('N'))
    $tempOutput = $tempBase + '.txt'

    try {
        Write-Host "OCR de l'image en cours..."
        Write-Host "Source      : $source"
        Write-Host "Destination : $output"
        Write-Host ''

        & $tesseract $source $tempBase '-l' $language '--psm' '3' 'txt'
        $code = $LASTEXITCODE
        if ($code -ne 0) {
            throw "Tesseract a échoué avec le code $code. Vérifiez que la langue fra est installée."
        }
        if (-not (Test-Path -LiteralPath $tempOutput -PathType Leaf)) {
            throw 'Tesseract a terminé sans créer le fichier texte temporaire.'
        }

        Move-Item -LiteralPath $tempOutput -Destination $output -ErrorAction Stop
    }
    finally {
        if (Test-Path -LiteralPath $tempOutput) {
            Remove-Item -LiteralPath $tempOutput -Force -ErrorAction SilentlyContinue
        }
    }

    Write-Host ''
    Write-Host "Texte OCR créé : $output"
    Write-Host 'Pensez à relire et corriger le texte automatiquement reconnu.'
    exit 0
}
catch {
    Write-Host ''
    [Console]::Error.WriteLine("ERREUR : $($_.Exception.Message)")
    exit 1
}

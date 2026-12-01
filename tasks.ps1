param(
    [ValidateSet("setup", "acquire", "pipeline", "dashboard-dev", "dashboard-build", "dashboard-preview", "test")]
    [string]$Task = "setup"
)

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
$Py = Join-Path $Root ".venv\Scripts\python.exe"
$Npm = "npm.cmd"

switch ($Task) {
    "setup" {
        if (-not (Test-Path (Join-Path $Root ".venv"))) {
            python -m venv (Join-Path $Root ".venv")
        }
        & $Py -m pip install --upgrade pip
        & $Py -m pip install -e (Join-Path $Root "pipeline[dev]")
        Push-Location (Join-Path $Root "dashboard")
        & $Npm install
        Pop-Location
    }
    "acquire" {
        & $Py -m pip install -e (Join-Path $Root "pipeline") --no-deps
        & $Py -m guardrepa acquire
    }
    "pipeline" {
        & $Py -m pip install -e (Join-Path $Root "pipeline") --no-deps
        & $Py -m guardrepa all
    }
    "dashboard-dev" {
        Push-Location (Join-Path $Root "dashboard")
        & $Npm run dev
        Pop-Location
    }
    "dashboard-build" {
        Push-Location (Join-Path $Root "dashboard")
        & $Npm run build
        Pop-Location
    }
    "dashboard-preview" {
        Push-Location (Join-Path $Root "dashboard")
        & $Npm run preview -- --host 127.0.0.1
        Pop-Location
    }
    "test" {
        & $Py -m pytest (Join-Path $Root "pipeline\tests") -q
        Push-Location (Join-Path $Root "dashboard")
        & $Npm test
        Pop-Location
    }
}

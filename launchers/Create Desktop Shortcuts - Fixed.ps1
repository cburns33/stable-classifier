# Create Desktop Shortcuts for Stable Classifier
# Fixed version using COM object properly

$DesktopPath = [Environment]::GetFolderPath("Desktop")
$ProjectPath = Get-Location

Write-Host "Creating desktop shortcuts..." -ForegroundColor Green

# Create COM object for shortcuts
$WScriptShell = New-Object -ComObject WScript.Shell

# Create shortcut for Streamlit Web Interface
$StreamlitShortcut = $WScriptShell.CreateShortcut("$DesktopPath\Strip Center Classifier (Web).lnk")
$StreamlitShortcut.TargetPath = "$ProjectPath\Start Web Interface.bat"
$StreamlitShortcut.WorkingDirectory = "$ProjectPath"
$StreamlitShortcut.Description = "Strip Center Classifier - Web Interface (Streamlit)"
$StreamlitShortcut.Save()

# Create shortcut for Simple Web Interface
$SimpleWebShortcut = $WScriptShell.CreateShortcut("$DesktopPath\Strip Center Classifier (Simple Web).lnk")
$SimpleWebShortcut.TargetPath = "$ProjectPath\Start Simple Web Interface.bat"
$SimpleWebShortcut.WorkingDirectory = "$ProjectPath"
$SimpleWebShortcut.Description = "Strip Center Classifier - Simple Web Interface (Flask)"
$SimpleWebShortcut.Save()

# Create shortcut for Desktop GUI
$GUIShortcut = $WScriptShell.CreateShortcut("$DesktopPath\Strip Center Classifier (Desktop GUI).lnk")
$GUIShortcut.TargetPath = "$ProjectPath\Start Desktop GUI.bat"
$GUIShortcut.WorkingDirectory = "$ProjectPath"
$GUIShortcut.Description = "Strip Center Classifier - Desktop GUI"
$GUIShortcut.Save()

# Create shortcut for Interactive CLI
$CLIShortcut = $WScriptShell.CreateShortcut("$DesktopPath\Strip Center Classifier (Interactive CLI).lnk")
$CLIShortcut.TargetPath = "$ProjectPath\Start Interactive CLI.bat"
$CLIShortcut.WorkingDirectory = "$ProjectPath"
$CLIShortcut.Description = "Strip Center Classifier - Interactive Command Line"
$CLIShortcut.Save()

Write-Host "Desktop shortcuts created successfully!" -ForegroundColor Green
Write-Host ""
Write-Host "Shortcuts created on your desktop:" -ForegroundColor Yellow
Write-Host "• Strip Center Classifier (Web) - Full-featured web interface" -ForegroundColor White
Write-Host "• Strip Center Classifier (Simple Web) - Lightweight web interface" -ForegroundColor White
Write-Host "• Strip Center Classifier (Desktop GUI) - Traditional desktop app" -ForegroundColor White
Write-Host "• Strip Center Classifier (Interactive CLI) - Command-line interface" -ForegroundColor White
Write-Host ""
Write-Host "Recommended: Use 'Strip Center Classifier (Web)' for the best experience!" -ForegroundColor Cyan

Read-Host "Press Enter to exit"

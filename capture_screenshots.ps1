$chrome = "C:\Program Files\Google\Chrome\Application\chrome.exe"
$outDir = "D:\B.Tech IV\Final Project\Project\Adaptive-Zero-Trust-AI-Framework--main (24)\Adaptive-Zero-Trust-AI-Framework--main\Project_Report_Output\Project_Screenshots"

$pages = @(
    @{ Name = "login_page.png"; Url = "http://localhost:3001/auth/login" },
    @{ Name = "register_page.png"; Url = "http://localhost:3001/auth/register" },
    @{ Name = "admin_login_page.png"; Url = "http://localhost:3001/admin/login" },
    @{ Name = "user_dashboard.png"; Url = "http://localhost:3001/dashboard" },
    @{ Name = "continuous_auth_page.png"; Url = "http://localhost:3001/security/continuous-auth" },
    @{ Name = "trust_policies_page.png"; Url = "http://localhost:3001/dashboard/policies" },
    @{ Name = "security_events_page.png"; Url = "http://localhost:3001/dashboard/security-events" },
    @{ Name = "admin_security_overview.png"; Url = "http://localhost:3001/admin/security" },
    @{ Name = "admin_threat_emulation.png"; Url = "http://localhost:3001/admin/phase4" },
    @{ Name = "admin_federated_learning.png"; Url = "http://localhost:3001/admin/federated-learning" },
    @{ Name = "admin_audit_logs.png"; Url = "http://localhost:3001/admin/audit" }
)

foreach ($p in $pages) {
    $targetPath = Join-Path $outDir $p.Name
    Write-Host "Capturing $($p.Name) from $($p.Url)..."
    $proc = Start-Process -FilePath $chrome -ArgumentList '--headless=new', '--no-sandbox', '--disable-gpu', '--window-size=1366,768', '--virtual-time-budget=2000', '--user-data-dir=C:\tmp\chrome_scr', "--screenshot=`"$targetPath`"", $p.Url -Wait -PassThru
    Write-Host "Captured $($p.Name) (ExitCode: $($proc.ExitCode))"
}
Write-Host "All screenshots captured successfully!"

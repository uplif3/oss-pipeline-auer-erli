# Test Gemini API Key
param(
    [Parameter(Mandatory=$true)]
    [string]$ApiKey
)

$body = @{
    contents = @(
        @{
            parts = @(
                @{ text = "You are a code reviewer. Find the security issue in this code: query = 'SELECT * FROM users WHERE name = ' + username" }
            )
        }
    )
} | ConvertTo-Json -Depth 5

$url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=$ApiKey"

try {
    $response = Invoke-RestMethod -Uri $url -Method POST -ContentType "application/json" -Body $body
    Write-Host ""
    Write-Host "=== Gemini API Test SUCCESS ===" -ForegroundColor Green
    Write-Host ""
    Write-Host $response.candidates[0].content.parts[0].text
    Write-Host ""
    Write-Host "===============================" -ForegroundColor Green
} catch {
    Write-Host ""
    Write-Host "=== Gemini API Test FAILED ===" -ForegroundColor Red
    Write-Host "Error: $($_.Exception.Message)" -ForegroundColor Red
    if ($_.ErrorDetails.Message) {
        $err = $_.ErrorDetails.Message | ConvertFrom-Json
        Write-Host "Details: $($err.error.message)" -ForegroundColor Red
        Write-Host "Status:  $($err.error.status)" -ForegroundColor Red
    }
    Write-Host "===============================" -ForegroundColor Red
}

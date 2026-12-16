$ErrorActionPreference = "Stop"

$compose = ".\exercice2_paiements_temps_reel\docker-compose.yml"
$eventId = [guid]::NewGuid().ToString()
$transactionId = "TEST-" + $eventId

$event = @{
    event_id = $eventId
    type = "PAIEMENT_INITIE"
    ts = (Get-Date).ToUniversalTime().ToString("o")
    transaction_id = $transactionId
    service_code = "CJ-B3"
    montant = 2000
    devise = "XOF"
    canal = "TMONEY"
    region = "Grand Lome"
} | ConvertTo-Json -Compress

$body = [System.Text.Encoding]::UTF8.GetBytes($event)

function Send-TestEvent {
    Invoke-RestMethod `
        -Uri "http://localhost:8000/events" `
        -Method Post `
        -ContentType "application/octet-stream" `
        -Body $body | Out-Null
}

function Get-Counts {
    docker exec paiements-postgres psql -U payments -d payments -t -A -F "|" -c "SELECT (SELECT COUNT(*) FROM raw_events WHERE event_id = '$eventId'), (SELECT COUNT(*) FROM canonical_events WHERE event_id = '$eventId'), (SELECT COUNT(*) FROM raw_events WHERE event_id = '$eventId' AND processing_status = 'PENDING'), (SELECT COUNT(*) FROM raw_events WHERE event_id = '$eventId' AND processing_status = 'DUPLICATE');"
}

Write-Host "1. Arret du worker..."
docker compose -f $compose stop worker
if ($LASTEXITCODE -ne 0) { throw "Impossible d'arreter le worker." }

Write-Host "2. Envoi du premier evenement..."
Send-TestEvent

Write-Host "3. Verification de sa mise en attente..."
$counts = (Get-Counts).Trim().Split("|")
if ($counts[0] -ne "1" -or $counts[2] -ne "1") {
    throw "L'evenement n'est pas reste en attente comme attendu."
}

Write-Host "4. Redemarrage du worker..."
docker compose -f $compose start worker
if ($LASTEXITCODE -ne 0) { throw "Impossible de redemarrer le worker." }

Write-Host "5. Attente du traitement..."
$deadline = (Get-Date).AddSeconds(60)
do {
    Start-Sleep -Seconds 2
    $counts = (Get-Counts).Trim().Split("|")
} until ($counts[1] -eq "1" -or (Get-Date) -gt $deadline)

if ($counts[1] -ne "1") {
    throw "Le worker n'a pas traite l'evenement dans le delai prevu."
}

Write-Host "6. Renvoi du meme evenement..."
Send-TestEvent

$deadline = (Get-Date).AddSeconds(30)
do {
    Start-Sleep -Seconds 2
    $counts = (Get-Counts).Trim().Split("|")
} until (($counts[0] -eq "2" -and $counts[1] -eq "1" -and $counts[3] -eq "1") -or (Get-Date) -gt $deadline)

if ($counts[0] -ne "2" -or $counts[1] -ne "1" -or $counts[3] -ne "1") {
    throw "La verification de deduplication a echoue."
}

Write-Host ""
Write-Host "SUCCES : reprise apres arret et deduplication verifiees."
Write-Host "Evenements bruts : $($counts[0])"
Write-Host "Evenements canoniques : $($counts[1])"
Write-Host "Doublons detectes : $($counts[3])"

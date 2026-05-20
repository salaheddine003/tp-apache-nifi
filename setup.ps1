# setup.ps1 - Cree les repertoires dans le conteneur NiFi et copie les donnees exemples
# Encodage : ASCII uniquement pour eviter les problemes d'affichage

# Fix encodage console
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8

Write-Host "=== Setup NiFi - Creation des repertoires et donnees ==="

# Creer tous les repertoires en une seule commande root
Write-Host "Creation des repertoires (root)..."
docker exec -u root nifi bash -c "mkdir -p /data/ex1/input /data/ex1/output /data/ex2/input /data/ex2/output /data/ex3/input /data/ex3/output/majeurs /data/ex3/output/mineurs /data/ex4/output /data/ex5/input /data/ex5/output /data/ex6/input /data/ex6/output /data/ex7/input /data/ex7/output && chown -R nifi:nifi /data && echo Repertoires_OK"

Write-Host "Copie des fichiers de donnees..."

docker cp "data\ex1\input\test.txt"      "nifi:/data/ex1/input/test.txt"
docker cp "data\ex2\input\employes.csv"  "nifi:/data/ex2/input/employes.csv"
docker cp "data\ex3\input\alice.json"    "nifi:/data/ex3/input/alice.json"
docker cp "data\ex3\input\bob.json"      "nifi:/data/ex3/input/bob.json"
docker cp "data\ex3\input\charlie.json"  "nifi:/data/ex3/input/charlie.json"
docker cp "data\ex5\input\produits.csv"  "nifi:/data/ex5/input/produits.csv"
docker cp "data\ex6\input\personne.json" "nifi:/data/ex6/input/personne.json"
docker cp "data\ex7\input\employes.xml"  "nifi:/data/ex7/input/employes.xml"

Write-Host ""
Write-Host "=== Repertoires et donnees prets ! ==="
Write-Host ""

# Verifier que NiFi ecoute sur le port 8443 (TCP, sans HTTPS)
Write-Host "Verification que NiFi est operationnel (port 8443)..."
$ready    = $false
$attempts = 0
while (-not $ready -and $attempts -lt 30) {
    $tcp = Test-NetConnection -ComputerName localhost -Port 8443 -WarningAction SilentlyContinue
    if ($tcp.TcpTestSucceeded) {
        $ready = $true
    } else {
        $attempts++
        Write-Host "  Port 8443 pas encore ouvert ($attempts/30)..."
        Start-Sleep -Seconds 10
    }
}

if ($ready) {
    Write-Host "NiFi est operationnel !"
    Write-Host "Lancement du script Python..."
    python setup_nifi_flows.py
} else {
    Write-Host "NiFi inaccessible. Verifiez: docker logs nifi"
    Write-Host "Relancez manuellement: python setup_nifi_flows.py"
}

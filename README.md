# Apache NiFi — 7 Exercices de Traitement de Données

**Auteur : Salaheddine Abbar**  
**Date : Mai 2026**  
**Technologie : Apache NiFi 2.9.0 (Docker)**

---

## Prérequis

- Docker Desktop installé et en cours d'exécution
- Python 3.x avec `requests` : `pip install requests`

---

## Démarrage rapide

### 1. Lancer le conteneur NiFi

```powershell
docker run -d --name nifi -p 8443:8443 apache/nifi:latest
```

### 2. Récupérer les credentials (attendre ~2 min)

```powershell
docker exec nifi bash -c "grep 'Generated Username\|Generated Password' /opt/nifi/nifi-current/logs/nifi-app.log"
```

### 3. Créer les dossiers et copier les données

```powershell
docker exec -u root nifi bash -c "mkdir -p /data/ex1/input /data/ex1/output /data/ex2/input /data/ex2/output /data/ex3/input /data/ex3/output/majeurs /data/ex3/output/mineurs /data/ex5/input /data/ex5/output /data/ex6/input /data/ex6/output /data/ex7/input /data/ex7/output && chown -R nifi:nifi /data"

docker cp data/ex1/input/test.txt       nifi:/data/ex1/input/
docker cp data/ex2/input/employes.csv   nifi:/data/ex2/input/
docker cp data/ex3/input/alice.json     nifi:/data/ex3/input/
docker cp data/ex3/input/bob.json       nifi:/data/ex3/input/
docker cp data/ex3/input/charlie.json   nifi:/data/ex3/input/
docker cp data/ex5/input/produits.csv   nifi:/data/ex5/input/
docker cp data/ex6/input/personne.json  nifi:/data/ex6/input/
docker cp data/ex7/input/employes.xml   nifi:/data/ex7/input/
```

### 4. Mettre à jour les credentials dans le script

Éditez `setup_nifi_flows.py` et renseignez `USERNAME` et `PASSWORD`.

### 5. Créer et démarrer les flows

```powershell
python setup_nifi_flows.py
python start_and_check.py
```

### 6. Accéder à l'interface NiFi

```
https://localhost:8443/nifi
```

---

## Structure du projet

```
nifi/
├── data/
│   ├── ex1/input/test.txt
│   ├── ex2/input/employes.csv
│   ├── ex3/input/alice.json, bob.json, charlie.json
│   ├── ex5/input/produits.csv
│   ├── ex6/input/personne.json
│   └── ex7/input/employes.xml
├── setup_nifi_flows.py   # Création automatique des 7 flows via API REST
├── start_and_check.py    # Démarrage + vérification des outputs
└── README.md
```

---

## Les 7 Exercices

| # | Titre | Input | Output | Processors clés |
|---|-------|-------|--------|-----------------|
| 1 | Copier un fichier | `test.txt` | `test.txt` | GetFile → PutFile |
| 2 | CSV → JSON | `employes.csv` | `employes.json` | GetFile → ConvertRecord → PutFile |
| 3 | Filtrer JSON (majeurs/mineurs) | `*.json` | `majeurs/` `mineurs/` | GetFile → EvaluateJsonPath → RouteOnAttribute → PutFile |
| 4 | Appel API REST | JSON généré | POST httpbin.org | GenerateFlowFile → InvokeHTTP |
| 5 | Reformater CSV | `produits.csv` | `produits.csv` | GetFile → ConvertRecord → PutFile |
| 6 | Reformater JSON | `personne.json` | `personne.json` | GetFile → EvaluateJsonPath → ReplaceText → PutFile |
| 7 | Reformater XML | `employes.xml` | `employes.xml` | GetFile → EvaluateXPath → ReplaceText → PutFile |

---

## Re-déclencher les flows

Les processors `GetFile` consomment les fichiers. Pour relancer :

```powershell
docker cp data/ex1/input/test.txt      nifi:/data/ex1/input/
docker cp data/ex2/input/employes.csv  nifi:/data/ex2/input/
# ... etc.
```

---

## Notes techniques (NiFi 2.x)

- Les valeurs des propriétés Controller Service utilisent des IDs internes :
  - `"Schema Access Strategy"` → `"csv-header-derived"` (pas `"Use String Fields From Header"`)
  - `"Schema Access Strategy"` → `"inherit-record-schema"` (pas `"Inherit Record Schema"`)
- Les propriétés Record Reader/Writer s'appellent `"Record Reader"` / `"Record Writer"`
- `InvokeHTTP` : la propriété URL s'appelle `"HTTP URL"` (pas `"Remote URL"`)
- `EvaluateJsonPath` et `EvaluateXPath` : la relation `unmatched` doit être auto-terminée

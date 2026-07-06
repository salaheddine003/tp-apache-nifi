# Apache NiFi Data Processing Lab

<p>
  <img alt="Apache NiFi" src="https://img.shields.io/badge/Apache_NiFi-2.x-0F6AB4?style=for-the-badge&logo=apache&logoColor=white">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-Required-2496ED?style=for-the-badge&logo=docker&logoColor=white">
  <img alt="Python" src="https://img.shields.io/badge/Python-Automation-3776AB?style=for-the-badge&logo=python&logoColor=white">
</p>

Seven Apache NiFi exercises focused on file ingestion, data format conversion, routing, REST calls, and automated flow creation through the NiFi API.

Author: **Salaheddine Abbar**

## Project Highlights

- Apache NiFi running with Docker
- Automated flow creation with Python scripts
- CSV, JSON, XML, and REST processing exercises
- Input datasets included in the repository
- Screenshots documenting each exercise
- Verification script for flow execution and outputs

## Exercises

| # | Exercise | Input | Output | Main processors |
| --- | --- | --- | --- | --- |
| 1 | Copy a file | `test.txt` | `test.txt` | GetFile, PutFile |
| 2 | Convert CSV to JSON | `employes.csv` | `employes.json` | GetFile, ConvertRecord, PutFile |
| 3 | Route JSON by age | `*.json` | `majeurs/`, `mineurs/` | EvaluateJsonPath, RouteOnAttribute |
| 4 | Call REST API | Generated JSON | HTTP response | GenerateFlowFile, InvokeHTTP |
| 5 | Reformat CSV | `produits.csv` | `produits.csv` | ConvertRecord |
| 6 | Reformat JSON | `personne.json` | `personne.json` | EvaluateJsonPath, ReplaceText |
| 7 | Reformat XML | `employes.xml` | `employes.xml` | EvaluateXPath, ReplaceText |

## Repository Structure

```text
data/
  ex1/input/test.txt
  ex2/input/employes.csv
  ex3/input/alice.json
  ex3/input/bob.json
  ex3/input/charlie.json
  ex5/input/produits.csv
  ex6/input/personne.json
  ex7/input/employes.xml
screenshots/
  01_login.png
  02_canvas_all.png
  99_canvas_final.png
  pg_Exercice_*.png
setup_nifi_flows.py
start_and_check.py
setup.ps1
RAPPORT.md
RAPPORT_Salaheddine_Abbar.pdf
README.md
```

## Prerequisites

- Docker Desktop running
- Python 3.x
- Python package `requests`

Install Python dependency:

```bash
pip install requests
```

## Quick Start

Start NiFi:

```powershell
docker run -d --name nifi -p 8443:8443 apache/nifi:latest
```

Wait around two minutes, then retrieve generated credentials:

```powershell
docker exec nifi bash -c "grep 'Generated Username\|Generated Password' /opt/nifi/nifi-current/logs/nifi-app.log"
```

Create folders inside the container:

```powershell
docker exec -u root nifi bash -c "mkdir -p /data/ex1/input /data/ex1/output /data/ex2/input /data/ex2/output /data/ex3/input /data/ex3/output/majeurs /data/ex3/output/mineurs /data/ex5/input /data/ex5/output /data/ex6/input /data/ex6/output /data/ex7/input /data/ex7/output && chown -R nifi:nifi /data"
```

Copy input files:

```powershell
docker cp data/ex1/input/test.txt      nifi:/data/ex1/input/
docker cp data/ex2/input/employes.csv  nifi:/data/ex2/input/
docker cp data/ex3/input/alice.json    nifi:/data/ex3/input/
docker cp data/ex3/input/bob.json      nifi:/data/ex3/input/
docker cp data/ex3/input/charlie.json  nifi:/data/ex3/input/
docker cp data/ex5/input/produits.csv  nifi:/data/ex5/input/
docker cp data/ex6/input/personne.json nifi:/data/ex6/input/
docker cp data/ex7/input/employes.xml  nifi:/data/ex7/input/
```

Update `USERNAME` and `PASSWORD` in `setup_nifi_flows.py`, then create and start the flows:

```powershell
python setup_nifi_flows.py
python start_and_check.py
```

Open NiFi:

```text
https://localhost:8443/nifi
```

## Screenshots

The `screenshots/` directory contains visual proof of the completed flows:

- Login page
- Full NiFi canvas
- Final canvas
- One screenshot per exercise

## Re-run the Exercises

`GetFile` processors consume input files. To rerun a flow, copy the required input file again into the NiFi container.

Example:

```powershell
docker cp data/ex1/input/test.txt nifi:/data/ex1/input/
```

## NiFi 2.x Notes

- Controller Service properties use internal IDs for schema access strategies.
- Record Reader and Record Writer properties must be set explicitly.
- `InvokeHTTP` uses the `HTTP URL` property.
- `EvaluateJsonPath` and `EvaluateXPath` need the `unmatched` relationship to be auto-terminated.

## What This Project Demonstrates

- Apache NiFi flow design
- Data ingestion and routing
- CSV, JSON, and XML processing
- REST API integration
- Automation with NiFi API
- Technical documentation with screenshots and reports

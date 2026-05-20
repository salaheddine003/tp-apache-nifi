# Rapport de Travaux Pratiques — Apache NiFi

| | |
|---|---|
| **Étudiant** | Salaheddine Abbar |
| **Date** | 20 Mai 2026 |
| **Sujet** | Traitement de données avec Apache NiFi |
| **Version NiFi** | 2.9.0 (Docker) |
| **Environnement** | Windows 11, Docker Desktop, Python 3.12 |

---

## 1. Introduction

Apache NiFi est une plateforme open-source de traitement et de routage de flux de données. Elle permet de concevoir des pipelines de données via une interface graphique, en connectant des **processors** entre eux par des flux (FlowFiles).

Dans ce TP, 7 exercices ont été réalisés couvrant les cas d'usage courants : copie de fichiers, transformation de formats (CSV, JSON, XML), filtrage conditionnel et appel d'API REST.

**Architecture de déploiement :**

```
┌─────────────────────────────────────────────┐
│              Docker Container               │
│                                             │
│   ┌─────────────────────────────────────┐   │
│   │         Apache NiFi 2.9.0           │   │
│   │    https://localhost:8443/nifi      │   │
│   └─────────────────────────────────────┘   │
│                                             │
│   /data/ex1/input  →  /data/ex1/output      │
│   /data/ex2/input  →  /data/ex2/output      │
│   ...                                       │
└─────────────────────────────────────────────┘
```

---

## 2. Environnement technique

### Déploiement

NiFi a été déployé via Docker avec la commande :

```bash
docker run -d --name nifi -p 8443:8443 apache/nifi:latest
```

L'interface est accessible en HTTPS sur le port 8443. Les credentials sont générés automatiquement au premier démarrage et récupérables dans les logs.

### Automatisation

Un script Python (`setup_nifi_flows.py`) utilise l'**API REST NiFi** pour créer automatiquement les 7 process groups, leurs processors, Controller Services et connexions, sans intervention manuelle dans l'UI.

---

## 3. Vue globale de l'interface NiFi

L'écran principal montre les 7 process groups actifs (indicateur vert ▶) sur le canvas :

```
┌──────────────────────┐  ┌──────────────────────┐  ┌──────────────────────┐
│  Exercice 1          │  │  Exercice 2           │  │  Exercice 3          │
│  Copier un fichier   │  │  CSV vers JSON        │  │  Filtrer JSON        │
│  ▶ 2  Read/Write ✓  │  │  ▶ 3  Read/Write ✓   │  │  ▶ 5  Read/Write ✓  │
└──────────────────────┘  └──────────────────────┘  └──────────────────────┘

┌──────────────────────┐  ┌──────────────────────┐  ┌──────────────────────┐
│  Exercice 4          │  │  Exercice 5           │  │  Exercice 6          │
│  API REST            │  │  Formater CSV         │  │  Formater JSON       │
│  ▶ 2  Read/Write ✓  │  │  ▶ 3  Read/Write ✓   │  │  ▶ 4  Read/Write ✓  │
└──────────────────────┘  └──────────────────────┘  └──────────────────────┘

┌──────────────────────┐
│  Exercice 7          │
│  Formater XML        │
│  ▶ 4  Read/Write ✓  │
└──────────────────────┘
```

> *Capture d'écran UI NiFi : 7 process groups actifs, 23 processors en cours d'exécution, 0 erreur*

---

## 4. Exercice 1 — Copier un fichier

### Objectif
Copier automatiquement un fichier d'un répertoire source vers un répertoire destination.

### Pipeline

```
GetFile ──────────────────────────► PutFile
/data/ex1/input/                    /data/ex1/output/
```

### Configuration

| Processor | Propriété | Valeur |
|-----------|-----------|--------|
| GetFile | Input Directory | `/data/ex1/input` |
| GetFile | Keep Source File | `false` |
| PutFile | Directory | `/data/ex1/output` |
| PutFile | Conflict Resolution | `replace` |

### Fichier source

```
Bonjour, ceci est un fichier test pour l'exercice 1.
Ce fichier va être copié d'un répertoire source vers un répertoire
destination avec NiFi.
```

### Résultat

Le fichier `test.txt` apparaît identique dans `/data/ex1/output/`. Le flow a traité **298 bytes en entrée / 149 bytes en sortie**.

---

## 5. Exercice 2 — Transformer des données CSV en JSON

### Objectif
Lire un fichier CSV et le convertir automatiquement en JSON structuré.

### Pipeline

```
GetFile ──► ConvertRecord ──────────────────────────► PutFile
            (CSVReader /                              /data/ex2/output/
             JsonRecordSetWriter)
```

### Controller Services utilisés

| Service | Type | Propriété clé |
|---------|------|---------------|
| CSVReader | `org.apache.nifi.csv.CSVReader` | Schema Access Strategy: `csv-header-derived` |
| JsonRecordSetWriter | `org.apache.nifi.json.JsonRecordSetWriter` | Schema Access Strategy: `inherit-record-schema` |

### Fichier source (`employes.csv`)

```csv
id,nom,age,ville
1,Alice,25,Paris
2,Bob,30,Lyon
3,Charlie,17,Marseille
4,Diana,22,Bordeaux
```

### Résultat (`employes.json`)

```json
[ {
  "id" : "1",
  "nom" : "Alice",
  "age" : "25",
  "ville" : "Paris"
}, {
  "id" : "2",
  "nom" : "Bob",
  "age" : "30",
  "ville" : "Lyon"
}, {
  "id" : "3",
  "nom" : "Charlie",
  "age" : "17",
  "ville" : "Marseille"
}, {
  "id" : "4",
  "nom" : "Diana",
  "age" : "22",
  "ville" : "Bordeaux"
} ]
```

**Résultat** : 609 bytes lus → 494 bytes JSON produits ✓

---

## 6. Exercice 3 — Extraire et filtrer des données JSON

### Objectif
Lire des fichiers JSON individuels, extraire l'âge, et router les personnes vers deux dossiers : **majeurs** (≥ 18 ans) et **mineurs** (< 18 ans).

### Pipeline

```
                               ┌──► PutFile (majeurs/)
GetFile ──► EvaluateJsonPath ──► RouteOnAttribute ──┤
                                                    └──► PutFile (mineurs/)
```

### Logique de routage

| Relation | Condition | Destination |
|----------|-----------|-------------|
| `majeur` | `${age:ge(18)}` = true | `/data/ex3/output/majeurs/` |
| `unmatched` | `${age:ge(18)}` = false | `/data/ex3/output/mineurs/` |

### Fichiers source

| Fichier | Âge | Classification |
|---------|-----|----------------|
| `alice.json` | 25 | Majeure ✓ |
| `bob.json` | 30 | Majeur ✓ |
| `charlie.json` | 17 | Mineur ✓ |

### Résultat

```
/data/ex3/output/majeurs/  →  alice.json, bob.json
/data/ex3/output/mineurs/  →  charlie.json
```

**Résultat** : 3 fichiers correctement triés ✓

---

## 7. Exercice 4 — Envoi de données à une API REST

### Objectif
Générer un message JSON et l'envoyer en POST vers une API REST externe.

### Pipeline

```
GenerateFlowFile ──────────────────────────► InvokeHTTP (POST)
{"nom":"Alice","age":25,"ville":"Paris"}     https://httpbin.org/post
```

### Configuration

| Processor | Propriété | Valeur |
|-----------|-----------|--------|
| GenerateFlowFile | Custom Text | `{"nom": "Alice", "age": 25, "ville": "Paris"}` |
| GenerateFlowFile | Scheduling | `30 sec` |
| InvokeHTTP | HTTP URL | `https://httpbin.org/post` |
| InvokeHTTP | http.method | `POST` |

### Résultat

Le processor envoie toutes les 30 secondes un POST HTTP vers `httpbin.org/post`. L'API répond avec un echo JSON confirmant la réception des données. **475 bytes envoyés / 360 bytes reçus** ✓

---

## 8. Exercice 5 — Formater des fichiers CSV

### Objectif
Lire un fichier CSV et le réécrire dans un format normalisé via les Record Services de NiFi.

### Pipeline

```
GetFile ──► ConvertRecord ──────────────────────────► PutFile
            (CSVReader /                              /data/ex5/output/
             CSVRecordSetWriter)
```

### Fichier source (`produits.csv`)

```csv
reference,nom,prix,stock
P001,ordinateur portable,899.99,50
P002,souris sans fil,29.99,200
P003,clavier mecanique,129.99,75
P004,ecran 24 pouces,299.99,30
```

### Résultat

Le fichier CSV est lu, parsé par le CSVReader (schéma inféré depuis l'en-tête), puis réécrit proprement par le CSVRecordSetWriter. **475 bytes lus → 315 bytes produits** ✓

---

## 9. Exercice 6 — Formater des fichiers JSON

### Objectif
Lire un fichier JSON, extraire ses champs via JsonPath, et réécrire un nouveau JSON avec des noms de champs normalisés en majuscules.

### Pipeline

```
GetFile ──► EvaluateJsonPath ──► ReplaceText ──► PutFile
            (extrait champs)     (reformate)     /data/ex6/output/
```

### Fichier source (`personne.json`)

```json
{"id": 1, "name": "Alice Dupont", "age": 25, "city": "Paris"}
```

### Template de reformatage (ReplaceText)

```json
{
  "ID": "${json.id}",
  "NOM": "${json.name}",
  "AGE": ${json.age},
  "VILLE": "${json.city}"
}
```

### Résultat

```json
{
  "ID": "1",
  "NOM": "Alice Dupont",
  "AGE": 25,
  "VILLE": "Paris"
}
```

**Résultat** : 335 bytes lus → 209 bytes produits (JSON reformaté avec clés normalisées) ✓

---

## 10. Exercice 7 — Formater des fichiers XML

### Objectif
Lire un fichier XML, extraire les données via XPath, et générer un nouveau XML restructuré.

### Pipeline

```
GetFile ──► EvaluateXPath ──► ReplaceText ──► PutFile
            (extrait champs)   (reformate)    /data/ex7/output/
```

### Fichier source (`employes.xml`)

```xml
<employees>
  <employee>
    <name>Alice Dupont</name>
    <department>Informatique</department>
  </employee>
  <employee>
    <name>Bob Martin</name>
    <department>Ressources Humaines</department>
  </employee>
</employees>
```

### Expressions XPath utilisées

| Attribut | Expression |
|----------|-----------|
| `xml.name.1` | `//employee[1]/name/text()` |
| `xml.dept.1` | `//employee[1]/department/text()` |
| `xml.name.2` | `//employee[2]/name/text()` |
| `xml.dept.2` | `//employee[2]/department/text()` |

### Résultat

```xml
<?xml version="1.0" encoding="UTF-8"?>
<rapport>
  <employe>
    <nom>Alice Dupont</nom>
    <departement>Informatique</departement>
  </employe>
  <employe>
    <nom>Bob Martin</nom>
    <departement>Ressources Humaines</departement>
  </employe>
</rapport>
```

**Résultat** : 12 KB lus → 11.05 KB produits (XML restructuré) ✓

---

## 11. Bilan des résultats

| Exercice | Description | Status | Read/Write |
|----------|-------------|--------|------------|
| EX1 | Copie de fichier | ✅ Fonctionnel | 298 / 149 bytes |
| EX2 | CSV → JSON | ✅ Fonctionnel | 609 / 494 bytes |
| EX3 | Filtrage JSON (majeurs/mineurs) | ✅ Fonctionnel | 513 / 171 bytes |
| EX4 | Appel API REST (httpbin.org) | ✅ Fonctionnel | 475 / 360 bytes |
| EX5 | Reformatage CSV | ✅ Fonctionnel | 475 / 315 bytes |
| EX6 | Reformatage JSON | ✅ Fonctionnel | 335 / 209 bytes |
| EX7 | Reformatage XML | ✅ Fonctionnel | 12 KB / 11.05 KB |

**7/7 exercices opérationnels — 0 erreur — 23 processors actifs**

---

## 12. Difficultés rencontrées et solutions

### Problème 1 : Incompatibilité NiFi 2.x / propriétés Controller Services

**Symptôme** : Les Controller Services restaient bloqués en état `ENABLING` et les processors en `INVALID`.

**Cause** : NiFi 2.x utilise des identifiants internes différents des libellés affichés dans l'UI :

| Libellé UI (NiFi 1.x) | ID interne (NiFi 2.x) |
|----------------------|----------------------|
| `Use String Fields From Header` | `csv-header-derived` |
| `Inherit Record Schema` | `inherit-record-schema` |

**Solution** : Utiliser les IDs internes dans l'API REST.

---

### Problème 2 : Noms de propriétés Record Reader/Writer

**Symptôme** : `ConvertRecord` affichait `Record Reader is required` malgré la présence de la propriété.

**Cause** : Les propriétés s'appellent `"Record Reader"` et `"Record Writer"` mais le script utilisait `"record-reader"` et `"record-writer"`.

**Solution** : Corriger les noms de propriétés.

---

### Problème 3 : Relations non connectées (EvaluateJsonPath / EvaluateXPath)

**Symptôme** : Processors en `INVALID` — `Relationship 'unmatched' is not connected`.

**Cause** : NiFi oblige à gérer toutes les relations de sortie (les connecter ou les auto-terminer).

**Solution** : Ajouter `"unmatched"` à `autoTerminatedRelationships`.

---

### Problème 4 : InvokeHTTP — nom de propriété URL

**Symptôme** : `Unexpected char 0x20 at 6 in header name: Remote URL`.

**Cause** : La propriété URL s'appelle `"HTTP URL"` en NiFi 2.x, pas `"Remote URL"`.

**Solution** : Renommer la propriété dans le script.

---

## 13. Conclusion

Ce TP a permis de prendre en main Apache NiFi pour la mise en place de pipelines de traitement de données. Les 7 exercices couvrent les fonctionnalités essentielles de NiFi :

- **Ingestion** : lecture de fichiers locaux (GetFile)
- **Transformation** : conversion de formats via Record Services (ConvertRecord)
- **Routage conditionnel** : filtrage par attributs (RouteOnAttribute)
- **Intégration** : appel d'API REST (InvokeHTTP)
- **Formatage** : restructuration de données JSON/XML (EvaluateJsonPath, ReplaceText)

La migration vers NiFi 2.x a introduit des changements d'API qui ont nécessité une adaptation des scripts d'automatisation. Ces ajustements ont été documentés pour servir de référence.

---

*Rapport rédigé par **Salaheddine Abbar** — TP Apache NiFi — Mai 2026*

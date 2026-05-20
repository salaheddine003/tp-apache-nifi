#!/usr/bin/env python3
"""
setup_nifi_flows.py
Crée automatiquement les 7 flows NiFi via l'API REST.
Prérequis : pip install requests
"""

import requests
import json
import time
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_URL  = "https://localhost:8443/nifi-api"
USERNAME  = "9115d518-cd67-4121-922d-04fe2c28a1c6"
PASSWORD  = "abs2CTLkoYWN2MPeTBcolzQVM52rFxIz"


# ---------------------------------------------------------------------------
# Client NiFi REST API
# ---------------------------------------------------------------------------
class NiFiClient:
    def __init__(self):
        self.session = requests.Session()
        self.session.verify = False
        self.headers = {}

    def authenticate(self):
        resp = self.session.post(
            f"{BASE_URL}/access/token",
            data={"username": USERNAME, "password": PASSWORD},
        )
        resp.raise_for_status()
        token = resp.text.strip()
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }
        print("✓ Authentification réussie")

    def get(self, path):
        return self.session.get(f"{BASE_URL}{path}", headers=self.headers)

    def post(self, path, body):
        return self.session.post(f"{BASE_URL}{path}", headers=self.headers, json=body)

    def put(self, path, body):
        return self.session.put(f"{BASE_URL}{path}", headers=self.headers, json=body)

    # --- Process Group helpers ---
    def get_root_pg_id(self):
        r = self.get("/flow/process-groups/root")
        r.raise_for_status()
        return r.json()["processGroupFlow"]["id"]

    def create_process_group(self, parent_id, name, x=0.0, y=0.0):
        body = {
            "revision": {"version": 0},
            "component": {"name": name, "position": {"x": x, "y": y}},
        }
        r = self.post(f"/process-groups/{parent_id}/process-groups", body)
        r.raise_for_status()
        return r.json()["id"]

    # --- Processor helpers ---
    def create_processor(self, pg_id, proc_type, name, x, y,
                         properties=None, auto_terminate=None, scheduling="10 sec"):
        body = {
            "revision": {"version": 0},
            "component": {
                "type": proc_type,
                "name": name,
                "position": {"x": x, "y": y},
                "config": {
                    "schedulingStrategy": "TIMER_DRIVEN",
                    "schedulingPeriod": scheduling,
                    "properties": properties or {},
                    "autoTerminatedRelationships": auto_terminate or [],
                },
            },
        }
        r = self.post(f"/process-groups/{pg_id}/processors", body)
        if not r.ok:
            raise RuntimeError(f"create_processor '{name}': {r.status_code} {r.text[:300]}")
        return r.json()["id"]

    def update_processor(self, proc_id, extra_properties, auto_terminate=None):
        """Lit le révision actuelle puis met à jour les propriétés."""
        r = self.get(f"/processors/{proc_id}")
        r.raise_for_status()
        data = r.json()
        rev = data["revision"]
        cfg = data["component"]["config"]
        cfg["properties"].update(extra_properties)
        if auto_terminate is not None:
            cfg["autoTerminatedRelationships"] = auto_terminate
        body = {"revision": rev, "component": {"id": proc_id, "config": cfg}}
        r2 = self.put(f"/processors/{proc_id}", body)
        r2.raise_for_status()

    # --- Controller Service helpers ---
    def create_controller_service(self, pg_id, cs_type, name, properties=None):
        body = {
            "revision": {"version": 0},
            "component": {
                "type": cs_type,
                "name": name,
                "properties": properties or {},
            },
        }
        r = self.post(f"/process-groups/{pg_id}/controller-services", body)
        if not r.ok:
            raise RuntimeError(f"create_cs '{name}': {r.status_code} {r.text[:300]}")
        return r.json()["id"]

    def enable_controller_service(self, cs_id):
        r = self.get(f"/controller-services/{cs_id}")
        r.raise_for_status()
        rev = r.json()["revision"]
        body = {"revision": rev, "state": "ENABLED", "disconnectedNodeAcknowledged": False}
        r2 = self.put(f"/controller-services/{cs_id}/run-status", body)
        if not r2.ok:
            print(f"  ⚠ enable_cs {cs_id}: {r2.status_code} {r2.text[:200]}")
        time.sleep(1)

    # --- Connection helpers ---
    def create_connection(self, pg_id, src_id, dst_id, relationships,
                          src_type="PROCESSOR", dst_type="PROCESSOR"):
        body = {
            "revision": {"version": 0},
            "component": {
                "source":      {"id": src_id, "type": src_type, "groupId": pg_id},
                "destination": {"id": dst_id, "type": dst_type, "groupId": pg_id},
                "selectedRelationships": relationships,
            },
        }
        r = self.post(f"/process-groups/{pg_id}/connections", body)
        if not r.ok:
            raise RuntimeError(f"create_connection {src_id}→{dst_id}: {r.status_code} {r.text[:300]}")
        return r.json()["id"]


# ---------------------------------------------------------------------------
# Exercice 1 : Copier un fichier d'un répertoire à un autre
# GetFile → PutFile
# ---------------------------------------------------------------------------
def setup_exercise_1(c, root_id):
    print("\n[EX1] Copier un fichier d'un répertoire à un autre")
    pg = c.create_process_group(root_id, "Exercice 1 - Copier un fichier", 100, 100)

    get_file = c.create_processor(
        pg, "org.apache.nifi.processors.standard.GetFile",
        "GetFile", 200, 200,
        {"Input Directory": "/data/ex1/input", "Keep Source File": "false"},
        auto_terminate=[],
    )
    put_file = c.create_processor(
        pg, "org.apache.nifi.processors.standard.PutFile",
        "PutFile", 600, 200,
        {"Directory": "/data/ex1/output", "Conflict Resolution Strategy": "replace"},
        auto_terminate=["success", "failure"],
    )
    c.create_connection(pg, get_file, put_file, ["success"])
    print("  ✓ Exercice 1 créé")


# ---------------------------------------------------------------------------
# Exercice 2 : Transformer des données CSV en JSON
# GetFile → ConvertRecord (CSVReader / JsonRecordSetWriter) → PutFile
# ---------------------------------------------------------------------------
def setup_exercise_2(c, root_id):
    print("\n[EX2] Transformer des données CSV en JSON")
    pg = c.create_process_group(root_id, "Exercice 2 - CSV vers JSON", 700, 100)

    csv_reader = c.create_controller_service(
        pg, "org.apache.nifi.csv.CSVReader", "CSVReader",
        {"Schema Access Strategy": "csv-header-derived"},
    )
    json_writer = c.create_controller_service(
        pg, "org.apache.nifi.json.JsonRecordSetWriter", "JsonRecordSetWriter",
        {
            "Schema Access Strategy": "inherit-record-schema",
            "Pretty Print JSON": "true",
        },
    )
    c.enable_controller_service(csv_reader)
    c.enable_controller_service(json_writer)

    get_file = c.create_processor(
        pg, "org.apache.nifi.processors.standard.GetFile",
        "GetFile CSV", 200, 200,
        {"Input Directory": "/data/ex2/input", "File Filter": ".*\\.csv", "Keep Source File": "false"},
    )
    convert = c.create_processor(
        pg, "org.apache.nifi.processors.standard.ConvertRecord",
        "ConvertRecord CSV→JSON", 550, 200,
        {"Record Reader": csv_reader, "Record Writer": json_writer},
        auto_terminate=["failure"],
    )
    put_file = c.create_processor(
        pg, "org.apache.nifi.processors.standard.PutFile",
        "PutFile JSON", 900, 200,
        {"Directory": "/data/ex2/output", "Conflict Resolution Strategy": "replace"},
        auto_terminate=["success", "failure"],
    )
    c.create_connection(pg, get_file, convert,   ["success"])
    c.create_connection(pg, convert,   put_file, ["success"])
    print("  ✓ Exercice 2 créé")


# ---------------------------------------------------------------------------
# Exercice 3 : Extraire et filtrer des données JSON
# GetFile → EvaluateJsonPath → RouteOnAttribute → PutFile (majeurs / mineurs)
# ---------------------------------------------------------------------------
def setup_exercise_3(c, root_id):
    print("\n[EX3] Extraire et filtrer des données JSON")
    pg = c.create_process_group(root_id, "Exercice 3 - Filtrer JSON", 1300, 100)

    get_file = c.create_processor(
        pg, "org.apache.nifi.processors.standard.GetFile",
        "GetFile JSON", 200, 200,
        {"Input Directory": "/data/ex3/input", "File Filter": ".*\\.json", "Keep Source File": "false"},
    )
    eval_json = c.create_processor(
        pg, "org.apache.nifi.processors.standard.EvaluateJsonPath",
        "EvaluateJsonPath", 550, 200,
        {
            "Destination": "flowfile-attribute",
            "Return Type":  "auto-detect",
            "age":  "$.age",
            "name": "$.name",
        },
        auto_terminate=["failure", "unmatched"],
    )
    route = c.create_processor(
        pg, "org.apache.nifi.processors.standard.RouteOnAttribute",
        "RouteOnAttribute (majeur/mineur)", 900, 200,
        {
            "Routing Strategy": "Route to Property name",
            "majeur": "${age:ge(18)}",
        },
        auto_terminate=[],
    )
    put_majeur = c.create_processor(
        pg, "org.apache.nifi.processors.standard.PutFile",
        "PutFile Majeurs", 1250, 80,
        {"Directory": "/data/ex3/output/majeurs", "Conflict Resolution Strategy": "replace"},
        auto_terminate=["success", "failure"],
    )
    put_mineur = c.create_processor(
        pg, "org.apache.nifi.processors.standard.PutFile",
        "PutFile Mineurs", 1250, 320,
        {"Directory": "/data/ex3/output/mineurs", "Conflict Resolution Strategy": "replace"},
        auto_terminate=["success", "failure"],
    )
    c.create_connection(pg, get_file,  eval_json,  ["success"])
    c.create_connection(pg, eval_json, route,      ["matched"])
    c.create_connection(pg, route,     put_majeur, ["majeur"])
    c.create_connection(pg, route,     put_mineur, ["unmatched"])
    print("  ✓ Exercice 3 créé")


# ---------------------------------------------------------------------------
# Exercice 4 : Envoi de données à une API REST
# GenerateFlowFile → InvokeHTTP (POST vers httpbin.org)
# ---------------------------------------------------------------------------
def setup_exercise_4(c, root_id):
    print("\n[EX4] Envoi de données à une API REST")
    pg = c.create_process_group(root_id, "Exercice 4 - API REST", 100, 700)

    gen = c.create_processor(
        pg, "org.apache.nifi.processors.standard.GenerateFlowFile",
        "GenerateFlowFile", 200, 200,
        {
            "File Size":    "0B",
            "Data Format":  "Text",
            "Custom Text":  '{"nom": "Alice", "age": 25, "ville": "Paris"}',
            "Unique FlowFiles": "false",
        },
        scheduling="30 sec",
    )
    http = c.create_processor(
        pg, "org.apache.nifi.processors.standard.InvokeHTTP",
        "InvokeHTTP POST", 600, 200,
        {
            "HTTP URL":      "https://httpbin.org/post",
            "http.method":   "POST",
        },
        auto_terminate=["Original", "Response", "Retry", "No Retry", "Failure"],
    )
    c.create_connection(pg, gen, http, ["success"])
    print("  ✓ Exercice 4 créé  (cible: https://httpbin.org/post)")


# ---------------------------------------------------------------------------
# Exercice 5 : Formater des fichiers CSV
# GetFile → ConvertRecord (CSVReader / CSVRecordSetWriter) → PutFile
# ---------------------------------------------------------------------------
def setup_exercise_5(c, root_id):
    print("\n[EX5] Formater des fichiers CSV")
    pg = c.create_process_group(root_id, "Exercice 5 - Formater CSV", 700, 700)

    csv_reader = c.create_controller_service(
        pg, "org.apache.nifi.csv.CSVReader", "CSVReader-Ex5",
        {"Schema Access Strategy": "csv-header-derived"},
    )
    csv_writer = c.create_controller_service(
        pg, "org.apache.nifi.csv.CSVRecordSetWriter", "CSVRecordSetWriter-Ex5",
        {"Schema Access Strategy": "inherit-record-schema"},
    )
    c.enable_controller_service(csv_reader)
    c.enable_controller_service(csv_writer)

    get_file = c.create_processor(
        pg, "org.apache.nifi.processors.standard.GetFile",
        "GetFile CSV", 100, 200,
        {"Input Directory": "/data/ex5/input", "File Filter": ".*\\.csv", "Keep Source File": "false"},
    )
    convert = c.create_processor(
        pg, "org.apache.nifi.processors.standard.ConvertRecord",
        "ConvertRecord CSV→CSV", 500, 200,
        {"Record Reader": csv_reader, "Record Writer": csv_writer},
        auto_terminate=["failure"],
    )
    put_file = c.create_processor(
        pg, "org.apache.nifi.processors.standard.PutFile",
        "PutFile CSV formate", 900, 200,
        {"Directory": "/data/ex5/output", "Conflict Resolution Strategy": "replace"},
        auto_terminate=["success", "failure"],
    )
    c.create_connection(pg, get_file, convert,  ["success"])
    c.create_connection(pg, convert,  put_file, ["success"])
    print("  ✓ Exercice 5 cree")


# ---------------------------------------------------------------------------
# Exercice 6 : Formater des fichiers JSON
# GetFile → EvaluateJsonPath → ReplaceText → PutFile
# ---------------------------------------------------------------------------
def setup_exercise_6(c, root_id):
    print("\n[EX6] Formater des fichiers JSON")
    pg = c.create_process_group(root_id, "Exercice 6 - Formater JSON", 1300, 700)

    get_file = c.create_processor(
        pg, "org.apache.nifi.processors.standard.GetFile",
        "GetFile JSON", 200, 200,
        {"Input Directory": "/data/ex6/input", "File Filter": ".*\\.json", "Keep Source File": "false"},
    )
    eval_json = c.create_processor(
        pg, "org.apache.nifi.processors.standard.EvaluateJsonPath",
        "EvaluateJsonPath", 550, 200,
        {
            "Destination":  "flowfile-attribute",
            "Return Type":  "scalar",
            "json.id":   "$.id",
            "json.name": "$.name",
            "json.age":  "$.age",
            "json.city": "$.city",
        },
        auto_terminate=["failure", "unmatched"],
    )
    replace = c.create_processor(
        pg, "org.apache.nifi.processors.standard.ReplaceText",
        "ReplaceText (reformater JSON)", 900, 200,
        {
            "Search Value":        "(?s).*",
            "Replacement Value":   (
                '{\n'
                '  "ID": "${json.id}",\n'
                '  "NOM": "${json.name}",\n'
                '  "AGE": ${json.age},\n'
                '  "VILLE": "${json.city}"\n'
                '}'
            ),
            "Replacement Strategy": "Regex Replace",
        },
        auto_terminate=["failure"],
    )
    put_file = c.create_processor(
        pg, "org.apache.nifi.processors.standard.PutFile",
        "PutFile JSON formaté", 1250, 200,
        {"Directory": "/data/ex6/output", "Conflict Resolution Strategy": "replace"},
        auto_terminate=["success", "failure"],
    )
    c.create_connection(pg, get_file,  eval_json, ["success"])
    c.create_connection(pg, eval_json, replace,   ["matched"])
    c.create_connection(pg, replace,   put_file,  ["success"])
    print("  ✓ Exercice 6 créé")


# ---------------------------------------------------------------------------
# Exercice 7 : Formater des fichiers XML
# GetFile → EvaluateXPath → ReplaceText → PutFile
# ---------------------------------------------------------------------------
def setup_exercise_7(c, root_id):
    print("\n[EX7] Formater des fichiers XML")
    pg = c.create_process_group(root_id, "Exercice 7 - Formater XML", 100, 1300)

    get_file = c.create_processor(
        pg, "org.apache.nifi.processors.standard.GetFile",
        "GetFile XML", 200, 200,
        {"Input Directory": "/data/ex7/input", "File Filter": ".*\\.xml", "Keep Source File": "false"},
    )
    eval_xpath = c.create_processor(
        pg, "org.apache.nifi.processors.standard.EvaluateXPath",
        "EvaluateXPath", 550, 200,
        {
            "Destination":      "flowfile-attribute",
            "Return Type":      "string",
            "xml.name.1":       "//employee[1]/name/text()",
            "xml.dept.1":       "//employee[1]/department/text()",
            "xml.name.2":       "//employee[2]/name/text()",
            "xml.dept.2":       "//employee[2]/department/text()",
        },
        auto_terminate=["failure", "unmatched"],
    )
    replace = c.create_processor(
        pg, "org.apache.nifi.processors.standard.ReplaceText",
        "ReplaceText (reformater XML)", 900, 200,
        {
            "Search Value":        "(?s).*",
            "Replacement Value":   (
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<rapport>\n'
                '  <employe>\n'
                '    <nom>${xml.name.1}</nom>\n'
                '    <departement>${xml.dept.1}</departement>\n'
                '  </employe>\n'
                '  <employe>\n'
                '    <nom>${xml.name.2}</nom>\n'
                '    <departement>${xml.dept.2}</departement>\n'
                '  </employe>\n'
                '</rapport>'
            ),
            "Replacement Strategy": "Regex Replace",
        },
        auto_terminate=["failure"],
    )
    put_file = c.create_processor(
        pg, "org.apache.nifi.processors.standard.PutFile",
        "PutFile XML formaté", 1250, 200,
        {"Directory": "/data/ex7/output", "Conflict Resolution Strategy": "replace"},
        auto_terminate=["success", "failure"],
    )
    c.create_connection(pg, get_file,   eval_xpath, ["success"])
    c.create_connection(pg, eval_xpath, replace,    ["matched"])
    c.create_connection(pg, replace,    put_file,   ["success"])
    print("  ✓ Exercice 7 créé")


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("=" * 60)
    print("  Setup NiFi - 7 exercices")
    print("=" * 60)

    client = NiFiClient()
    client.authenticate()
    root_id = client.get_root_pg_id()
    print(f"Root Process Group : {root_id}")

    setup_exercise_1(client, root_id)
    setup_exercise_2(client, root_id)
    setup_exercise_3(client, root_id)
    setup_exercise_4(client, root_id)
    setup_exercise_5(client, root_id)
    setup_exercise_6(client, root_id)
    setup_exercise_7(client, root_id)

    print("\n" + "=" * 60)
    print("  Tous les flows sont créés avec succès !")
    print("  Accédez à NiFi : https://localhost:8443/nifi")
    print("=" * 60)

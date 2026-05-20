import requests, urllib3, time, subprocess
urllib3.disable_warnings()
BASE = "https://localhost:8443/nifi-api"
s = requests.Session(); s.verify = False
r = s.post(f"{BASE}/access/token", data={"username":"9115d518-cd67-4121-922d-04fe2c28a1c6","password":"abs2CTLkoYWN2MPeTBcolzQVM52rFxIz"})
h = {"Authorization": f"Bearer {r.text.strip()}", "Content-Type": "application/json"}

root = s.get(f"{BASE}/flow/process-groups/root", headers=h).json()["processGroupFlow"]["id"]
pgs = s.get(f"{BASE}/process-groups/{root}/process-groups", headers=h).json()["processGroups"]
print(f"Found {len(pgs)} process groups")

# Check validation first
print("\nValidation check:")
all_ok = True
for pg in pgs:
    pg_id = pg["id"]
    pg_name = pg["component"]["name"]
    procs = s.get(f"{BASE}/process-groups/{pg_id}/processors", headers=h).json().get("processors", [])
    for proc in procs:
        vs = proc["component"].get("validationStatus","?")
        ve = proc["component"].get("validationErrors",[])
        if vs == "INVALID":
            all_ok = False
            print(f"  INVALID: {pg_name} / {proc['component']['name']}")
            for e in ve:
                print(f"    {e}")

if all_ok:
    print("  All processors VALID!")

# Start all PGs
print("\nStarting all process groups...")
for pg in pgs:
    pg_id = pg["id"]
    r2 = s.put(f"{BASE}/flow/process-groups/{pg_id}", headers=h, json={"id": pg_id, "state": "RUNNING"})
    print(f"  {pg['component']['name']}: {r2.status_code}")

print("\nWaiting 25s for processing...")
time.sleep(25)

print("\nOutput check:")
for d in ["ex1/output","ex2/output","ex3/output/majeurs","ex3/output/mineurs","ex5/output","ex6/output","ex7/output"]:
    out = subprocess.run(["docker","exec","nifi","bash","-c",f"ls /data/{d} 2>/dev/null"], capture_output=True, text=True)
    files = out.stdout.strip()
    status = "✓" if files else "✗"
    print(f"  {status} /data/{d}: {files or '(empty)'}")

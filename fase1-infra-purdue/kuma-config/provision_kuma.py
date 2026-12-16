import asyncio
import getpass
import json
from pathlib import Path
from uptime_kuma_api import UptimeKumaApi, MonitorType

KUMA_URL = "http://localhost:3001"
CONFIG_PATH = Path(__file__).with_name("kuma_monitors_purdue.json")


async def run():
    username = input("Usuario admin de Uptime Kuma: ").strip()
    password = getpass.getpass("Password admin de Uptime Kuma: ")
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))

    api = UptimeKumaApi(KUMA_URL)
    api.login(username, password)

    existing = {m["name"]: m["id"] for m in api.get_monitors()}
    created_ids = []

    for group in cfg["groups"]:
        for m in group["monitors"]:
            if m["name"] in existing:
                created_ids.append(existing[m["name"]])
                continue
            data = api._build_monitor_data(
                type=MonitorType.PING,
                name=m["name"],
                hostname=m["hostname"],
                interval=max(20, int(m.get("interval", 20))),
                retryInterval=max(20, int(m.get("retryInterval", 20))),
                maxretries=int(m.get("maxretries", 2)),
            )
            data["conditions"] = "[]"
            res = api._call("add", data)
            created_ids.append(res["monitorID"])
            print(f"[+] Creado monitor: {m['name']} -> {m['hostname']}")

    slug = cfg["status_page"]["slug"]
    title = cfg["status_page"]["title"]
    try:
        api.add_status_page(title=title, slug=slug)
        print(f"[+] Creada Status Page: {KUMA_URL}/status/{slug}")
    except Exception:
        print(f"[i] Status Page '{slug}' ya existente o actualizada")

    api.disconnect()


if __name__ == "__main__":
    asyncio.run(run())

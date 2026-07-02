#!/usr/bin/env python3
"""Wiki sync bot — generates Markdown docs from YAML sources and pushes to Outline."""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests
import yaml


def load_config(path="config.yml"):
    with open(path) as f:
        return yaml.safe_load(f)


def load_source(path):
    with open(path) as f:
        return yaml.safe_load(f)


def render_service(service):
    lines = [
        f"# {service['name']}",
        "",
        f"**Description** : {service['description']}",
        "",
        f"**Owner** : {service.get('owner', 'N/A')}",
        "",
        f"**Statut** : {service.get('status', 'N/A')}",
        "",
        f"**URL** : {service.get('url', 'N/A')}",
        "",
        "## Stack technique",
        "",
    ]
    for item in service.get("stack", []):
        lines.append(f"- {item}")
    lines.append("")
    lines.append(f"*Dernière mise à jour : {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}*")
    lines.append("")
    return "\n".join(lines)


def render_server(server):
    lines = [
        f"# {server['hostname']}",
        "",
        f"| Propriété | Valeur |",
        f"|---|---|",
        f"| IP | `{server['ip']}` |",
        f"| Rôle | {server['role']} |",
        f"| OS | {server.get('os', 'N/A')} |",
        f"| CPU | {server.get('cpu', 'N/A')} |",
        f"| RAM | {server.get('ram_gb', 'N/A')} Go |",
        f"| Tags | {', '.join(server.get('tags', []))} |",
        "",
        f"*Dernière mise à jour : {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}*",
        "",
    ]
    return "\n".join(lines)


def outline_find_collection(base_url, token, collection_name):
    resp = requests.post(
        f"{base_url}/api/collections.list",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json={},
    )
    resp.raise_for_status()
    for col in resp.json().get("data", []):
        if col["name"] == collection_name:
            return col["id"]
    return None


def outline_upsert_doc(base_url, token, collection_id, title, text):
    search = requests.post(
        f"{base_url}/api/documents.search",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json={"query": title, "collectionId": collection_id},
    )
    search.raise_for_status()

    existing = None
    for doc in search.json().get("data", []):
        if doc["document"]["title"] == title:
            existing = doc["document"]
            break

    if existing:
        resp = requests.post(
            f"{base_url}/api/documents.update",
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            json={"id": existing["id"], "text": text, "append": False},
        )
    else:
        resp = requests.post(
            f"{base_url}/api/documents.create",
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            json={"title": title, "text": text, "collectionId": collection_id, "publish": True},
        )
    resp.raise_for_status()
    return resp.json()


def dry_run_output(name, content, output_dir="output"):
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    safe_name = name.lower().replace(" ", "-").replace("/", "-")
    path = f"{output_dir}/{safe_name}.md"
    with open(path, "w") as f:
        f.write(content)
    return path


def main():
    config = load_config()
    dry_run = config.get("dry_run", True)
    base_url = config["outline"]["base_url"]
    collection_name = config["outline"]["collection_name"]
    token = os.environ.get("OUTLINE_API_TOKEN", "")

    if not dry_run and not token:
        print("ERROR: OUTLINE_API_TOKEN not set and dry_run is false")
        sys.exit(1)

    collection_id = None
    if not dry_run:
        collection_id = outline_find_collection(base_url, token, collection_name)
        if not collection_id:
            print(f"ERROR: collection '{collection_name}' not found")
            sys.exit(1)

    stats = {"synced": 0, "errors": 0}

    for source_cfg in config.get("sources", []):
        data = load_source(source_cfg["file"])
        template = source_cfg["template"]

        if template == "service":
            items = data.get("services", [])
            renderer = render_service
        elif template == "server":
            items = data.get("servers", [])
            renderer = render_server
        else:
            print(f"WARN: unknown template '{template}', skipping")
            continue

        for item in items:
            name = item.get("name") or item.get("hostname")
            content = renderer(item)

            try:
                if dry_run:
                    path = dry_run_output(name, content)
                    print(f"  DRY-RUN: {path}")
                else:
                    outline_upsert_doc(base_url, token, collection_id, name, content)
                    print(f"  SYNCED: {name}")
                stats["synced"] += 1
            except Exception as e:
                print(f"  ERROR: {name} — {e}")
                stats["errors"] += 1

    print(f"\nDone: {stats['synced']} synced, {stats['errors']} errors")
    if stats["errors"] > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
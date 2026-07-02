# Wiki Sync Bot

Bot de synchronisation d'inventaire vers un wiki Outline. Transforme des sources YAML (services, serveurs) en pages Markdown structurées, poussées via l'API Outline ou en sortie locale (dry-run).

Inspiré de workflows de documentation automatisée réalisés en production.

## Fonctionnement
sources/*.yml → sync.py → Outline API (ou output/ en dry-run)

Le bot lit les fichiers YAML déclaratifs, applique un template (service ou server), et crée ou met à jour les documents dans une collection Outline. En mode dry-run, les documents sont écrits dans `output/`.

## Sources

| Fichier | Contenu | Template |
|---|---|---|
| `sources/services.yml` | Inventaire des services internes | Nom, description, stack, owner, statut |
| `sources/servers.yml` | Inventaire des serveurs | Hostname, IP, rôle, OS, specs, tags |

## Utilisation locale

```bash
# Dry-run (par défaut)
pip install -r requirements.txt
python sync.py
cat output/uptime-kuma.md

# Avec Outline
export OUTLINE_API_TOKEN="ol_api_..."
# Mettre dry_run: false dans config.yml
python sync.py
```

## Docker

```bash
docker build -t wiki-sync-bot .

# Dry-run
docker run -v $(pwd)/output:/app/output wiki-sync-bot

# Avec Outline
docker run -e OUTLINE_API_TOKEN="ol_api_..." wiki-sync-bot
```

## Pipeline GitHub Actions

Le workflow se déclenche sur modification des fichiers `sources/` ou manuellement (`workflow_dispatch`). En dry-run, les documents générés sont commités dans `output/`.

## Ce que ce projet démontre

- Intégration API REST (Outline wiki, upsert documents)
- Documentation as Code (YAML → Markdown → wiki)
- Templates de rendu multi-types (services, serveurs)
- Mode dry-run pour test sans dépendance externe
- CI/CD event-driven (trigger sur path `sources/`)
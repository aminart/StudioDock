"""Nouveautés d'une mise à jour, tirées du CHANGELOG.md déposé à côté des versions de l'app."""
import json
import os
import shutil
import time
import zipfile
from pathlib import Path

import pytest

from conftest import ICI, port_libre

CHANGELOG = """# Historique de Bis

## [Non publié]

- Pas encore sorti.

## [2.1.0] — 2026-12-08

### Ajouté

- Export Word, avec la table
  des matières.
- Les captures gardent leurs annotations.

### Corrigé

- Un projet renommé garde son historique.

## [2.0.1] - 2026-11-24

- Ouverture depuis un lecteur réseau.

## [2.0.0] — 2026-11-01

### Ajouté

- Première version.
"""


@pytest.fixture(autouse=True)
def _sans_cache():
    from app import notes

    notes._cache.clear()
    yield
    notes._cache.clear()


def test_lire_le_changelog():
    from app import notes

    sections = notes.lire(CHANGELOG)
    assert [s["version"] for s in sections] == ["2.1.0", "2.0.1", "2.0.0"]  # « Non publié » ignoré
    assert sections[0]["date"] == "2026-12-08"
    assert sections[0]["groups"] == [
        {"title": "Ajouté", "items": ["Export Word, avec la table des matières.", "Les captures gardent leurs annotations."]},
        {"title": "Corrigé", "items": ["Un projet renommé garde son historique."]},
    ]
    assert sections[1] == {"version": "2.0.1", "date": "2026-11-24",
                           "groups": [{"title": None, "items": ["Ouverture depuis un lecteur réseau."]}]}
    assert notes.lire("Pas de versions ici.") == []
    beta = notes.lire("## [1.3.0-beta.2] — 2026-12-01\n\n- Essai.\n\n## [1.2.0]\n\n- Stable.\n")
    assert [s["version"] for s in beta] == ["1.3.0-beta.2", "1.2.0"] and beta[1]["date"] is None


def test_repartir_entre_installee_et_disponible():
    from app import notes

    sections = notes.lire(CHANGELOG)
    r = notes.repartir(sections, "2.0.0", "2.1.0")
    assert [s["version"] for s in r["news"]] == ["2.1.0", "2.0.1"]  # versions sautées comprises
    assert [s["version"] for s in r["previous"]] == ["2.0.0"]
    # Version pas encore déposée (CHANGELOG en avance) : pas montrée
    r = notes.repartir(sections, "2.0.0", "2.0.1")
    assert [s["version"] for s in r["news"]] == ["2.0.1"]
    # À jour : rien de nouveau, tout l'historique en « précédentes »
    r = notes.repartir(sections, "2.1.0", None)
    assert r["news"] == [] and len(r["previous"]) == 3
    # Pas installée : la version proposée
    r = notes.repartir(sections, None, "2.1.0")
    assert [s["version"] for s in r["news"]] == ["2.1.0"] and len(r["previous"]) == 2


def _partage(tmp_path):
    partage = tmp_path / "partage"
    (partage / "Projet B").mkdir(parents=True)
    shutil.copyfile(ICI / "fausse_app.py", partage / "Projet B" / "Bis-2.0.0.py")
    (partage / "StudioDock").mkdir()
    catalogue = {"apps": [{"id": "bis", "name": "Bis", "exe": "Bis", "port": port_libre(), "source": "Projet B"}]}
    (partage / "catalogue.json").write_text(json.dumps(catalogue), encoding="utf-8")
    return partage


def _attendre(client, condition, delai=20):
    fin = time.monotonic() + delai
    while time.monotonic() < fin:
        app = client.get("/api/apps").json()["apps"][0]
        if condition(app):
            return app
        time.sleep(0.2)
    raise AssertionError(f"délai dépassé : {app}")


def test_nouveautes_depuis_le_partage(client, maison, tmp_path):
    from app import main, notes

    partage = _partage(tmp_path)
    client.put("/api/settings", json={"shared_folder": str(partage)})
    client.post("/api/apps/bis/install")
    app = _attendre(client, lambda a: a["installed"] and a["progress"] is None)
    assert app["hasNotes"] is False  # sans CHANGELOG, rien ne change
    assert client.get("/api/apps/bis/notes").json()["news"] == []

    shutil.copyfile(ICI / "fausse_app.py", partage / "Projet B" / "Bis-2.1.0.py")
    (partage / "Projet B" / "CHANGELOG.md").write_text(CHANGELOG, encoding="utf-8")
    main._cache_partage.clear()
    notes._cache.clear()
    app = client.get("/api/apps").json()["apps"][0]
    assert app["update"] and app["hasNotes"]
    r = client.get("/api/apps/bis/notes").json()
    assert r["installed"] == "2.0.0" and r["available"] == "2.1.0"
    assert [s["version"] for s in r["news"]] == ["2.1.0", "2.0.1"]
    assert [s["version"] for s in r["previous"]] == ["2.0.0"]
    assert client.get("/api/apps/inconnue/notes").status_code == 404

    # Studio Dock lui-même : pas de nouvelle version, pas de nouveautés
    etat = client.get("/api/apps").json()
    assert etat["dock"]["update"] is None and etat["dock"]["hasNotes"] is False
    assert client.get("/api/dock/notes").json()["news"] == []


def test_notes_dans_le_catalogue_en_ligne(client, maison, tmp_path):
    prep = tmp_path / "preparation"
    (prep / "Proto").mkdir(parents=True)
    shutil.copyfile(ICI / "fausse_app.py", prep / "Proto" / "Proto-2.1.0.py")
    (prep / "Proto" / "CHANGELOG.md").write_text(CHANGELOG, encoding="utf-8")
    (prep / "StudioDock").mkdir()
    (prep / "StudioDock" / "CHANGELOG.md").write_text("## [9.0.0] — 2027-01-01\n\n- Plus vite.\n", encoding="utf-8")
    shutil.copyfile(ICI / "fausse_app.py", prep / "StudioDock" / "StudioDock-9.0.0.py")
    catalogue = {"apps": [{"id": "proto", "name": "Proto", "exe": "Proto", "port": port_libre(), "source": "Proto"}]}
    (prep / "catalogue.json").write_text(json.dumps(catalogue), encoding="utf-8")

    etat = client.post("/api/admin/catalogue", json={"folder": str(prep)}).json()
    assert etat["apps"][0]["notes"] and etat["studiodock"]["notes"]
    r = client.post("/api/admin/catalogue/build", json={
        "folder": str(prep), "links": {"proto": "https://sp/Proto"}, "studiodockLink": "https://sp/Dock",
        "catalogueLink": "https://sp/catalogue"})
    assert r.status_code == 200, r.text
    archive = Path(r.json()["zip"])
    with zipfile.ZipFile(archive) as z:
        assert sorted(z.namelist()) == ["catalogue.json", "notes/_studiodock.md", "notes/proto.md"]

    # Import chez un membre : les notes arrivent avec le catalogue, rien d'autre n'est extrait
    with zipfile.ZipFile(archive, "a") as z:
        z.writestr("notes/../../evasion.md", "non")
        z.writestr("notes/script.js", "non")
    cible = maison / "Telechargements" / archive.name
    shutil.copyfile(archive, cible)
    os.utime(cible, (time.time() - 10, time.time() - 10))
    etat = client.get("/api/apps").json()
    assert etat["source"] == "online"
    importe = maison / "catalogue-en-ligne" / "notes"
    assert sorted(f.name for f in importe.iterdir()) == ["_studiodock.md", "proto.md"]
    assert etat["apps"][0]["hasNotes"] and etat["dock"]["update"] == "9.0.0" and etat["dock"]["hasNotes"]
    r = client.get("/api/apps/proto/notes").json()
    assert r["installed"] is None and [s["version"] for s in r["news"]] == ["2.1.0"]
    dock = client.get("/api/dock/notes").json()
    assert [s["version"] for s in dock["news"]] == ["9.0.0"]

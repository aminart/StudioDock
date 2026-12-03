"""Canal beta : versions « -beta » du partage et apps « beta » du catalogue, réservées aux postes qui les reçoivent."""
import shutil

from app.recherche import _cle_version, est_beta

from conftest import ICI
from test_equipe import _apps, _attendre, _partage


def test_ordre_des_versions():
    assert _cle_version("1.3.0") > _cle_version("1.3.0-rc.1") > _cle_version("1.3.0-beta.2") > _cle_version("1.3.0-beta")
    assert _cle_version("1.3.0-beta") > _cle_version("1.2.9")
    assert est_beta("SpecGenerator-1.3.0-beta.2") and est_beta("1.3.0rc1") and not est_beta("Mapline_1.3.1_x64-setup")


def _ajouter_beta(partage):
    shutil.copyfile(ICI / "fausse_app.py", partage / "Demo" / "Demo-1.2.0-beta.py")
    shutil.copyfile(ICI / "fausse_app.py", partage / "Projet B" / "Bis-2.1.0-beta.1.py")
    (partage / "Essai").mkdir()
    shutil.copyfile(ICI / "fausse_app.py", partage / "Essai" / "Essai-0.1.0-beta.py")
    import json
    catalogue = json.loads((partage / "catalogue.json").read_text(encoding="utf-8"))
    catalogue["apps"].append({"id": "essai", "name": "Essai", "exe": "Essai", "port": 8999, "source": "Essai",
                              "mode": "beta"})
    (partage / "catalogue.json").write_text(json.dumps(catalogue), encoding="utf-8")


def test_beta_invisible_par_defaut(client, maison, tmp_path):
    partage = _partage(tmp_path)
    _ajouter_beta(partage)
    client.put("/api/settings", json={"shared_folder": str(partage)})
    apps = _attendre(client, lambda a: a["demo"]["version"] == "1.1.0" and a["demo"]["progress"] is None)
    assert "essai" not in apps  # app « beta » : seulement chez les testeurs
    assert apps["demo"]["version"] == "1.1.0" and not apps["demo"]["beta"]  # app imposée : jamais la beta
    assert apps["bis"]["availableVersion"] == "2.0.0"


def test_poste_testeur(client, maison, tmp_path):
    from app import main

    partage = _partage(tmp_path)
    _ajouter_beta(partage)
    (partage / "StudioDock").mkdir()
    (partage / "StudioDock" / "StudioDock-9.0.0-beta.py").write_text("")
    client.put("/api/settings", json={"shared_folder": str(partage)})
    assert client.get("/api/apps").json()["dock"]["update"] is None  # Studio Dock beta : ignoré par défaut

    assert client.put("/api/settings", json={"beta": True}).json()["beta"] is True
    etat = client.get("/api/apps").json()
    assert etat["dock"]["update"] == "9.0.0-beta"
    apps = _attendre(client, lambda a: a["demo"]["version"] == "1.1.0" and a["demo"]["progress"] is None)
    assert apps["essai"]["availableVersion"] == "0.1.0-beta"
    assert apps["bis"]["availableVersion"] == "2.1.0-beta.1"
    # Même chez un testeur, l'app imposée reste en version stable tant qu'il ne choisit pas la beta
    assert apps["demo"]["version"] == "1.1.0" and apps["demo"]["update"]

    client.post("/api/apps/demo/install")
    apps = _attendre(client, lambda a: a["demo"]["version"] == "1.2.0-beta" and a["demo"]["progress"] is None)
    assert apps["demo"]["beta"] and apps["demo"]["stableVersion"] == "1.1.0" and not apps["demo"]["update"]
    # La beta installée n'est pas écrasée par l'installation d'office de la version stable
    assert _apps(client)["demo"]["version"] == "1.2.0-beta"

    # Retour à la version stable
    client.post("/api/apps/demo/install?stable=true")
    apps = _attendre(client, lambda a: a["demo"]["version"] == "1.1.0" and a["demo"]["progress"] is None)
    assert not apps["demo"]["beta"] and apps["demo"]["stableVersion"] is None
    assert sorted(f.name for f in (maison / "apps" / "demo").iterdir()) == ["Demo-1.1.0.py"]

    # La version finale passe devant la beta
    client.post("/api/apps/demo/install")
    _attendre(client, lambda a: a["demo"]["version"] == "1.2.0-beta" and a["demo"]["progress"] is None)
    shutil.copyfile(ICI / "fausse_app.py", partage / "Demo" / "Demo-1.2.0.py")
    main._cache_partage.clear()
    assert _apps(client)["demo"]["availableVersion"] == "1.2.0"

    # Case décochée : les apps « beta » disparaissent
    client.put("/api/settings", json={"beta": False})
    assert "essai" not in _apps(client)

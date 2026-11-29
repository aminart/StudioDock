from app.catalogue import AppEntry
from app.recherche import dossier_web, trouver_native, trouver_web

from conftest import deposer


def _app(**champs):
    return AppEntry(**{"id": "specgen", "name": "SpecGen", "exe": "SpecGenerator", "port": 9010, **champs})


def test_version_la_plus_recente_choisie(maison):
    app = _app()
    assert trouver_web(app) is None
    deposer(maison, "specgen", "SpecGenerator-1.1.0.py")
    deposer(maison, "specgen", "SpecGenerator-1.10.0.py")
    deposer(maison, "specgen", "SpecGenerator-1.9.2.py")
    deposer(maison, "specgen", "SpecGeneratorBeta.py")  # autre programme : ignoré
    trouvee = trouver_web(app)
    assert trouvee.chemin.name == "SpecGenerator-1.10.0.py" and trouvee.version == "1.10.0"


def test_exe_sans_version_et_emplacements(maison):
    app = _app()
    (maison / "SpecGenerator.py").write_text("")
    assert trouver_web(app).chemin == maison / "SpecGenerator.py"
    deposer(maison, "SpecGenerator", "SpecGenerator.py")  # apps\<exe>\ passe avant le dossier racine
    assert trouver_web(app).chemin == maison / "apps" / "SpecGenerator" / "SpecGenerator.py"
    deposer(maison, "specgen", "SpecGenerator.py")  # apps\<id>\ en premier
    assert trouver_web(app).chemin == maison / "apps" / "specgen" / "SpecGenerator.py"
    assert dossier_web(app) == maison / "apps" / "specgen"


def test_emplacement_impose(maison):
    (maison / "ailleurs").mkdir()
    (maison / "ailleurs" / "SpecGenerator-2.0.0.py").write_text("")
    app = _app(path="ailleurs")
    assert trouver_web(app).version == "2.0.0"
    assert dossier_web(app) == maison / "ailleurs"
    assert trouver_web(_app(path="ailleurs/SpecGenerator-2.0.0.py")).chemin.name == "SpecGenerator-2.0.0.py"


def test_app_native_introuvable_ou_imposee(maison):
    app = AppEntry(id="mapline", name="Mapline", kind="native", exe="Mapline")
    assert trouver_native(app) is None
    (maison / "Mapline").mkdir()
    (maison / "Mapline" / "Mapline.exe").write_text("")
    assert trouver_native(AppEntry(id="mapline", name="Mapline", kind="native", exe="Mapline",
                                   path="Mapline")).chemin.name == "Mapline.exe"


def test_binaire_mac_sans_extension(maison):
    dossier = maison / "apps" / "specgen"
    dossier.mkdir(parents=True)
    for nom in ("SpecGenerator-1.1.0", "SpecGenerator-1.2.0", "SpecGenerator-1.3.0.exe"):  # l'exe Windows est ignoré
        (dossier / nom).write_text("")
    trouvee = trouver_web(_app())
    assert trouvee.chemin.name == "SpecGenerator-1.2.0" and trouvee.version == "1.2.0"


def test_application_mac(maison, monkeypatch):
    import plistlib

    from app import recherche

    bundle = maison / "Mapline.app" / "Contents"
    bundle.mkdir(parents=True)
    (bundle / "Info.plist").write_bytes(plistlib.dumps({"CFBundleShortVersionString": "1.3.1", "CFBundleExecutable": "mapline"}))
    monkeypatch.setattr(recherche, "IS_MAC", True)
    app = AppEntry(id="mapline", name="Mapline", kind="native", exe="Mapline", path=".")
    trouvee = trouver_native(app)
    assert trouvee.chemin.name == "Mapline.app" and trouvee.version == "1.3.1" and trouvee.processus == "mapline"


def _bundle(dossier, nom, executable, version):
    import plistlib

    contenu = dossier / nom / "Contents"
    (contenu / "MacOS").mkdir(parents=True)
    (contenu / "Info.plist").write_bytes(plistlib.dumps({"CFBundleShortVersionString": version,
                                                         "CFBundleExecutable": executable}))
    (contenu / "MacOS" / executable).write_text("")
    return contenu / "MacOS" / executable


def test_app_web_livree_en_application_mac(maison, monkeypatch):
    from app import recherche

    applications = maison / "Applications"
    applications.mkdir()
    monkeypatch.setattr(recherche, "IS_MAC", True)
    monkeypatch.setattr(recherche, "dossiers_applications", lambda: [applications])
    app = AppEntry(id="docanalyser", name="DocAnalyser", exe="DocAnalyser", port=8020)
    assert trouver_web(app) is None
    programme = _bundle(applications, "DocAnalyser.app", "DocAnalyser", "1.4.0")
    trouvee = trouver_web(app)
    assert trouvee.chemin == programme and trouvee.version == "1.4.0" and trouvee.processus == "DocAnalyser"
    # Déposée dans apps/<id>/, elle passe avant celle d'Applications
    locale = _bundle(maison / "apps" / "docanalyser", "DocAnalyser.app", "DocAnalyser", "1.5.0")
    assert trouver_web(app).chemin == locale


def test_alias_finder_ignore(maison, monkeypatch):
    from app import recherche

    monkeypatch.setattr(recherche, "IS_MAC", True)
    monkeypatch.setattr(recherche, "dossiers_applications", lambda: [])
    dossier = maison / "apps" / "docanalyser"
    dossier.mkdir(parents=True)
    (dossier / "DocAnalyser").write_bytes(b"book\x00\x00\x00\x00mark\x00\x00\x00\x00")  # alias Finder
    assert trouver_web(AppEntry(id="docanalyser", name="DocAnalyser", exe="DocAnalyser", port=8020)) is None

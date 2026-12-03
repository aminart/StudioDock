"""Trouver le programme d'une app et sa version.

App web : dans apps/<id>/ (ou apps/<exe>/, ou à la racine du dossier de Studio Dock), un fichier « <exe>… » :
  Windows : SpecGenerator.exe, SpecGenerator-1.1.0.exe ; Mac : SpecGenerator, SpecGenerator-1.1.0 (binaire exécutable).
  Plusieurs versions côte à côte : la plus récente gagne.
  Version beta : « -beta » (ou « -alpha », « -rc ») après le numéro, SpecGenerator-1.3.0-beta.2.exe. Dans le dossier
  partagé, elle n'est proposée qu'aux postes qui reçoivent les versions beta (Mon espace).
App native : emplacement imposé, sinon programme installé (Windows : registre ; Mac : dossier Applications),
  sinon dossiers d'installation usuels.
"""
from __future__ import annotations

import os
import plistlib
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from app import winapi
from app.catalogue import AppEntry
from app.info import home_dir

VERSION_NOM = re.compile(r"(\d+)\.(\d+)\.(\d+)(?:[-_. ]?(alpha|beta|rc)(?:[-_. ]?(\d+))?)?", re.IGNORECASE)
# Mac / Linux : ce que Path.suffix prend pour une extension dans « …-1.3.0 », « …-1.3.0-beta », « …-1.3.0-beta.2 »
SUFFIXE_VERSION = re.compile(r"\.(?=.)\d*(?:[-_ ]?(?:alpha|beta|rc)[-_ ]?\d*)?", re.IGNORECASE)
RANG_PRE = {"alpha": 0, "beta": 1, "rc": 2}  # une version finale (3) passe avant ses préversions
IS_MAC = sys.platform == "darwin"


@dataclass
class Trouvee:
    chemin: Path
    version: str | None
    processus: str | None = None  # app native : nom du processus à surveiller


def _nom_sans_extension(f: Path) -> str:
    """« SpecGenerator-1.1.0.exe » → « SpecGenerator-1.1.0 » ; « SpecGenerator-1.1.0 » (Mac) reste tel quel."""
    if f.suffix.lower() in (".exe", ".py"):
        return f.stem
    return f.name


ALIAS_FINDER = b"book\x00\x00\x00\x00mark"  # début d'un alias Finder : un raccourci, pas un programme


def _est_alias_finder(f: Path) -> bool:
    try:
        with open(f, "rb") as entree:
            return entree.read(len(ALIAS_FINDER)) == ALIAS_FINDER
    except OSError:
        return False


def _est_programme(f: Path) -> bool:
    if not f.is_file():
        return False
    suffixe = f.suffix.lower()
    if suffixe == ".py":
        return not winapi.IS_WIN  # apps de test et de développement
    if winapi.IS_WIN:
        return suffixe == ".exe"
    if suffixe == ".exe":
        return False
    # Mac / Linux : binaire sans extension (un suffixe purement numérique vient du numéro de version) ;
    # un alias Finder n'est pas exécutable (errno 8) : l'app qu'il désigne est cherchée à part (_app_mac_web)
    return (suffixe == "" or SUFFIXE_VERSION.fullmatch(suffixe) is not None) and not _est_alias_finder(f)


def _cle_version(version: str | None) -> tuple[int, ...]:
    """« 1.3.0-beta.2 » → (1, 3, 0, 1, 2) ; « 1.3.0 » → (1, 3, 0, 3, 0) : la version finale passe devant ses betas."""
    m = VERSION_NOM.search(version or "")
    if not m:
        return (-1,)
    majeur, mineur, correctif, pre, numero = m.groups()
    rang = RANG_PRE[pre.lower()] if pre else 3
    return (int(majeur), int(mineur), int(correctif), rang, int(numero or 0))


def _texte_version(m: re.Match[str]) -> str:
    majeur, mineur, correctif, pre, numero = m.groups()
    texte = f"{majeur}.{mineur}.{correctif}"
    if pre:
        texte += f"-{pre.lower()}" + (f".{numero}" if numero else "")
    return texte


def est_beta(version: str | None) -> bool:
    """Préversion (alpha, beta, rc) : réservée aux postes qui reçoivent les versions beta."""
    m = VERSION_NOM.search(version or "")
    return bool(m and m.group(4))


def _resoudre(relatif: str) -> Path:
    chemin = Path(os.path.expandvars(relatif)).expanduser()
    return chemin if chemin.is_absolute() else home_dir() / chemin


def _candidats(dossier: Path, exe: str) -> list[Path]:
    if not dossier.is_dir():
        return []
    prefixe = exe.lower()
    resultat = []
    for f in dossier.iterdir():
        nom = _nom_sans_extension(f)
        if (nom.lower().startswith(prefixe) and (len(nom) == len(prefixe) or not nom[len(prefixe)].isalpha())
                and _est_programme(f)):
            resultat.append(f)
    return resultat


def _version_de(chemin: Path) -> str | None:
    m = VERSION_NOM.search(_nom_sans_extension(chemin))
    if m:
        return _texte_version(m)
    return _version_fichier_cache(chemin)


_cache_versions: dict[tuple[str, float], str | None] = {}


def _version_fichier_cache(chemin: Path) -> str | None:
    try:
        cle = (str(chemin), chemin.stat().st_mtime)
    except OSError:
        return None
    if cle not in _cache_versions:
        _cache_versions[cle] = winapi.version_fichier(chemin)
    return _cache_versions[cle]


def _plus_recent(fichiers: list[Path]) -> Trouvee | None:
    if not fichiers:
        return None
    tries = sorted(fichiers, key=lambda f: (_cle_version(_version_de(f)), f.stat().st_mtime), reverse=True)
    return Trouvee(tries[0], _version_de(tries[0]))


def trouver_web(app: AppEntry) -> Trouvee | None:
    if app.path:
        cible = _resoudre(app.path)
        if cible.is_file():
            return Trouvee(cible, _version_de(cible))
        return _plus_recent(_candidats(cible, app.exe))
    dossiers = (home_dir() / "apps" / app.id, home_dir() / "apps" / app.exe, home_dir())
    for dossier in dossiers:
        if trouvee := _plus_recent(_candidats(dossier, app.exe)):
            return trouvee
    if IS_MAC:
        return _app_mac_web(app, list(dossiers[:2]) + dossiers_applications())
    return None


def dossiers_applications() -> list[Path]:
    return [Path("/Applications"), Path.home() / "Applications"]


def _app_mac_web(app: AppEntry, dossiers: list[Path]) -> Trouvee | None:
    """App web livrée en application Mac (DocAnalyser.app) : déposée dans apps/<id>/ ou installée dans
    Applications. On lance directement son programme (Contents/MacOS/…), pour lui passer --port et la suivre."""
    noms = {f"{app.exe}.app".lower(), f"{app.name}.app".lower()}
    for dossier in dossiers:
        try:
            bundles = [f for f in dossier.iterdir() if f.suffix == ".app" and f.name.lower() in noms and f.is_dir()]
        except OSError:
            continue
        for bundle in bundles:
            infos = _bundle_mac(bundle)
            if infos and infos.processus and (programme := bundle / "Contents" / "MacOS" / infos.processus).is_file():
                return Trouvee(programme, infos.version, infos.processus)
    return None


def dossier_web(app: AppEntry) -> Path:
    """Où déposer le programme d'une app web."""
    if app.path:
        cible = _resoudre(app.path)
        return cible.parent if cible.suffix else cible
    return home_dir() / "apps" / app.id


# --- Dossier partagé de l'équipe ---------------------------------------------------------------------------

def _est_installateur(f: Path) -> bool:
    if not f.is_file():
        return False
    suffixe = f.suffix.lower()
    if winapi.IS_WIN:
        return suffixe in (".exe", ".msi")
    if IS_MAC:
        return suffixe in (".dmg", ".pkg", ".zip")
    return suffixe in (".exe", ".msi", ".dmg", ".py")


def dossier_source(app: AppEntry, partage: Path) -> Path:
    return partage / (app.source or app.id)


def trouver_dans_partage(app: AppEntry, partage: Path | None, nom: str | None = None,
                         beta: bool = False) -> Trouvee | None:
    """Version la plus récente déposée dans le sous-dossier de l'app sur le partage.
    App web : son programme ; app native : son installateur (Mapline_1.3.1_x64-setup.exe…).
    Les versions beta ne sont retenues que si `beta` (poste qui les reçoit)."""
    if partage is None:
        return None
    dossier = dossier_source(app, partage)
    try:
        if not dossier.is_dir():
            return None
        prefixe = (nom or app.exe).lower()
        fichiers = []
        for f in dossier.iterdir():
            base = _nom_sans_extension(f) if f.suffix.lower() in (".exe", ".py") else f.stem
            if not base.lower().startswith(prefixe) or (len(base) > len(prefixe) and base[len(prefixe)].isalpha()):
                continue
            if not beta and est_beta(base):
                continue
            if (app.kind == "native" and _est_installateur(f)) or (app.copiee and _est_programme(f)):
                fichiers.append(f)
        return _plus_recent(fichiers)
    except OSError:
        return None


def plus_recente(disponible: str | None, installee: str | None) -> bool:
    return bool(disponible) and _cle_version(disponible) > _cle_version(installee)


# --- Apps natives ------------------------------------------------------------------------------------------

def _bundle_mac(chemin: Path) -> Trouvee | None:
    """Application Mac (.app) : version et nom du processus lus dans Contents/Info.plist."""
    try:
        infos = plistlib.loads((chemin / "Contents" / "Info.plist").read_bytes())
    except (OSError, ValueError, plistlib.InvalidFileException):
        return None
    return Trouvee(chemin, infos.get("CFBundleShortVersionString"), infos.get("CFBundleExecutable"))


def _trouver_native_mac(app: AppEntry) -> Trouvee | None:
    if app.path:
        cible = _resoudre(app.path)
        if cible.suffix != ".app":
            cible = cible / f"{app.name}.app"
        return _bundle_mac(cible)
    noms = {f"{app.install_name or app.name}.app", f"{app.exe}.app"}
    for base in (Path("/Applications"), Path.home() / "Applications"):
        for nom in noms:
            if (base / nom).is_dir() and (trouvee := _bundle_mac(base / nom)):
                return trouvee
    return None


_cache_installees: tuple[float, list[dict[str, str]]] = (0.0, [])


def _installees() -> list[dict[str, str]]:
    global _cache_installees
    if time.monotonic() - _cache_installees[0] > 30:
        _cache_installees = (time.monotonic(), winapi.applications_installees())
    return _cache_installees[1]


def trouver_native(app: AppEntry) -> Trouvee | None:
    if IS_MAC:
        return _trouver_native_mac(app)
    nom_exe = app.exe + ".exe"
    if app.path:
        cible = _resoudre(app.path)
        if cible.is_dir():
            cible = cible / nom_exe
        return Trouvee(cible, _version_de(cible), nom_exe) if cible.is_file() else None

    nom_installe = (app.install_name or app.name).lower()
    for prog in _installees():
        if not prog["DisplayName"].lower().startswith(nom_installe):
            continue
        possibles = []
        if prog.get("InstallLocation"):
            possibles.append(Path(prog["InstallLocation"].strip('"')) / nom_exe)
        if prog.get("DisplayIcon"):
            icone = prog["DisplayIcon"].split(",")[0].strip('"')
            if icone.lower().endswith(".exe"):
                possibles.append(Path(icone))
        for chemin in possibles:
            if chemin.is_file():
                return Trouvee(chemin, prog.get("DisplayVersion") or _version_de(chemin), chemin.name)

    if winapi.IS_WIN:
        bases = [os.environ.get("LOCALAPPDATA", ""), os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs"),
                 os.environ.get("ProgramFiles", ""), os.environ.get("ProgramFiles(x86)", "")]
        for base in filter(None, bases):
            chemin = Path(base) / app.name / nom_exe
            if chemin.is_file():
                return Trouvee(chemin, _version_de(chemin), nom_exe)
    return None

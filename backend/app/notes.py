"""Nouveautés des versions d'une app, tirées de son CHANGELOG.

Dossier partagé : CHANGELOG.md déposé à côté des versions de l'app (sous-dossier « source »), au format Keep a
Changelog que suivent les apps de la suite :

    ## [1.3.0] — 2026-12-08
    ### Ajouté
    - Une nouveauté.

Catalogue en ligne : « Préparer la mise en ligne » met ces fichiers dans le zip (notes/<id>.md), importés avec le
catalogue. Sans CHANGELOG, rien ne s'affiche. Le texte est montré tel quel (jamais interprété comme du HTML).
"""
from __future__ import annotations

import re
import threading
import time
from pathlib import Path

from app.recherche import _cle_version

FICHIER = "CHANGELOG.md"
DOSSIER = "notes"  # dans le zip du catalogue en ligne et dans catalogue-en-ligne/
CLE_DOCK = "_studiodock"  # notes de Studio Dock dans le zip (un id d'app ne commence jamais par « _ »)
TAILLE_MAX = 512 * 1024  # un CHANGELOG plus gros est ignoré

TITRE_VERSION = re.compile(r"^##\s+\[?v?(\d+\.\d+\.\d+[^\]\s]*)\]?\s*(?:[—–-]+\s*(.*?))?\s*$")
TITRE_GROUPE = re.compile(r"^###\s+(.+?)\s*$")
PUCE = re.compile(r"^\s{0,3}[-*+]\s+(.*)$")


def lire(texte: str) -> list[dict]:
    """Sections publiées, de la plus récente à la plus ancienne :
    [{"version", "date", "groups": [{"title": "Ajouté" | None, "items": ["…"]}]}]. « Non publié » est ignoré."""
    sections: list[dict] = []
    section: dict | None = None
    groupe: dict | None = None
    paragraphe: list[str] = []

    def _clore_paragraphe() -> None:
        nonlocal paragraphe
        if paragraphe and section is not None:
            nonlocal groupe
            if groupe is None:
                groupe = {"title": None, "items": []}
                section["groups"].append(groupe)
            groupe["items"].append(" ".join(paragraphe))
        paragraphe = []

    for ligne in texte.splitlines():
        if ligne.startswith("## ") or ligne.startswith("##\t"):
            _clore_paragraphe()
            m = TITRE_VERSION.match(ligne)
            section, groupe = None, None
            if m:
                section = {"version": m.group(1), "date": m.group(2) or None, "groups": []}
                sections.append(section)
            continue
        if section is None:
            continue
        if (m := TITRE_GROUPE.match(ligne)):
            _clore_paragraphe()
            groupe = {"title": m.group(1), "items": []}
            section["groups"].append(groupe)
        elif (m := PUCE.match(ligne)):
            _clore_paragraphe()
            paragraphe = [m.group(1).strip()]
        elif ligne.strip():
            paragraphe.append(ligne.strip())  # suite de la puce (ligne repliée) ou paragraphe
        else:
            _clore_paragraphe()
    _clore_paragraphe()
    for s in sections:
        s["groups"] = [g for g in s["groups"] if g["items"]]
    sections = [s for s in sections if s["groups"]]
    return sorted(sections, key=lambda s: _cle_version(s["version"]), reverse=True)


def repartir(sections: list[dict], installee: str | None, disponible: str | None) -> dict:
    """Nouveautés de la mise à jour (après la version installée, jusqu'à celle proposée) et versions précédentes.
    App pas encore installée : la version proposée tient lieu de nouveautés."""
    if disponible:
        haut = _cle_version(disponible)
        sections = [s for s in sections if _cle_version(s["version"]) <= haut]
    if installee:
        bas = _cle_version(installee)
        news = [s for s in sections if _cle_version(s["version"]) > bas] if disponible else []
        previous = [s for s in sections if _cle_version(s["version"]) <= bas]
    else:
        news, previous = sections[:1], sections[1:]
    return {"installed": installee, "available": disponible, "news": news, "previous": previous}


_cache: dict[str, tuple[float, tuple | None, list[dict]]] = {}
_verrou = threading.Lock()


def sections(fichier: Path | None) -> list[dict]:
    """Sections du fichier, relues seulement s'il a changé (et au plus toutes les 5 secondes : partage réseau)."""
    if fichier is None:
        return []
    cle = str(fichier)
    with _verrou:
        instant, signature, valeur = _cache.get(cle, (0.0, None, []))
    if time.monotonic() - instant < 5:
        return valeur
    try:
        stat = fichier.stat()
        nouvelle = (stat.st_mtime, stat.st_size)
        if nouvelle != signature:
            valeur = lire(fichier.read_text(encoding="utf-8", errors="replace")) if stat.st_size <= TAILLE_MAX else []
        signature = nouvelle
    except OSError:
        signature, valeur = None, []
    with _verrou:
        _cache[cle] = (time.monotonic(), signature, valeur)
    return valeur

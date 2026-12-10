"""API de Studio Dock et service de l'interface compilée (frontend/dist)."""
from __future__ import annotations

import asyncio
import os
import sys
import time
from pathlib import Path
from typing import Annotated, Any, Callable

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app import ia, installation, securite, journal, miseajour, modeles, notes, reglages, routes_edition, routes_ia, telechargements, winapi
from app.catalogue import DOSSIER_EN_LIGNE, AppEntry, Catalogue, Source, fichier_icone, partage_accessible
from app.info import (APP_ID, APP_NAME, EMPAQUETE, PLATEFORME, REPO_DIR, VERSION, dossier_installation_choisi, exe_dir,
                      home_dir, logs_dir, resources_dir)
from app.installeur import Installeur, installee
from app.pilote import ErreurAction, Pilote
from app.recherche import Trouvee, dossier_source, est_beta, plus_recente, trouver_dans_partage

app = FastAPI(title=APP_NAME, version=VERSION, docs_url=None, redoc_url=None, openapi_url=None)
securite.proteger(app, APP_NAME)  # API locale : refuse les autres sites et le DNS rebinding (voir securite.py)
source = Source()
pilote = Pilote()
installeur = Installeur(pilote)
# Sélecteur de dossier natif, fourni par la fenêtre (pywebview) ; None dans le navigateur
choisir_dossier: Callable[[], str | None] | None = None
# Fenêtre (pywebview) : réduire, ou fermer pour de bon après confirmation ; None dans le navigateur
reduire_fenetre: Callable[[], None] | None = None
fermer_fenetre: Callable[[], None] | None = None
# Ramener la fenêtre au premier plan quand on relance Studio Dock alors qu'il tourne déjà
afficher_fenetre: Callable[[], None] | None = None

_cache_partage: dict[str, tuple[float, Trouvee | None]] = {}


@app.exception_handler(Exception)
async def erreur_inattendue(_requete, exc: Exception):
    """Erreur imprévue : écrite dans le journal de Studio Dock (logs\\studiodock.log), message court à l'interface."""
    import traceback

    try:
        logs_dir().mkdir(parents=True, exist_ok=True)
        with open(logs_dir() / "studiodock.log", "a", encoding="utf-8") as journal:
            journal.write(f"\n[{time.strftime('%Y-%m-%d %H:%M:%S')}] {_requete.method} {_requete.url.path}\n")
            journal.write("".join(traceback.format_exception(exc)))
    except OSError:
        pass
    return JSONResponse(status_code=500, content={"detail": f"Erreur inattendue de Studio Dock : {exc}"})


def _disponible(entree: AppEntry, partage: Path | None) -> Trouvee | None:
    """Dernière version sur le partage, relue au plus toutes les 5 secondes (partage réseau parfois lent).
    Catalogue en ligne : la version publiée indiquée dans le catalogue."""
    if source.origine == "online":  # sans lien, impossible de la télécharger : pas disponible
        return Trouvee(Path(), entree.version) if entree.version and entree.link else None
    if partage is None:
        return None
    beta = reglages.recoit_les_betas()
    cle = f"{partage}|{entree.id}|{entree.source}|{entree.exe}|{beta}"
    instant, trouvee = _cache_partage.get(cle, (0.0, None))
    if time.monotonic() - instant > 5:
        trouvee = trouver_dans_partage(entree, partage, beta=beta)
        _cache_partage[cle] = (time.monotonic(), trouvee)
    return trouvee


def _stable(entree: AppEntry) -> str | None:
    """Dernière version stable du partage, proposée à la place d'une beta installée."""
    if source.origine != "shared":
        return None
    stable = trouver_dans_partage(entree, _partage_lisible())
    return stable.version if stable else None


def _partage_lisible() -> Path | None:
    """Dossier partagé utilisable pour installer : réglé, accessible et avec un catalogue."""
    return source.partage if source.origine == "shared" and partage_accessible(source.partage) else None


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "app": APP_ID, "name": APP_NAME, "version": VERSION}


def _fichier_notes(entree: AppEntry | None) -> Path | None:
    """CHANGELOG de l'app (de Studio Dock si None) : à côté de ses versions sur le partage, ou importé avec le
    catalogue en ligne (notes/<id>.md)."""
    if source.origine == "online":
        return home_dir() / DOSSIER_EN_LIGNE / notes.DOSSIER / f"{entree.id if entree else notes.CLE_DOCK}.md"
    partage = _partage_lisible()
    if partage is None:
        return None
    dossier = dossier_source(entree, partage) if entree else partage / source.lire().studiodock.source
    return dossier / notes.FICHIER


def _app_ou_404(app_id: str) -> AppEntry:
    entree = source.trouver(app_id)
    if entree is None:
        raise HTTPException(404, f"Application inconnue : {app_id}")
    return entree


def _carte(entree: AppEntry, etat: dict[str, Any], vues: set[str]) -> dict[str, Any]:
    equipe = source.origine != "local"
    est_installee, version_locale = installee(entree)
    if not equipe:
        est_installee = True  # liste locale : toutes les apps sont « mes applications »
    disponible = _disponible(entree, _partage_lisible())
    copie = installeur.en_cours(entree.id)
    return {
        **entree.model_dump(exclude={"path", "install_name", "source"}),
        "iconUrl": f"/api/apps/{entree.id}/icon" if fichier_icone(entree, source.partage) else None,
        **etat,
        "installed": est_installee,
        "availableVersion": disponible.version if disponible else None,
        "update": bool(disponible) and est_installee and equipe and plus_recente(disponible.version, version_locale),
        # Version beta installée : badge « Beta », et retour possible à la dernière version stable du partage
        "beta": est_installee and est_beta(version_locale),
        "stableVersion": _stable(entree) if equipe and est_beta(version_locale) else None,
        "progress": copie.progres if copie and not copie.fini else None,
        "installError": copie.erreur if copie else None,
        "isNew": equipe and not est_installee and entree.id not in vues,
        "waiting": source.origine == "online" and telech.en_attente(entree.id),
        "hasNotes": equipe and bool(notes.sections(_fichier_notes(entree))),
    }


def _visibles(catalogue: Catalogue) -> list[AppEntry]:
    if source.origine == "local":
        return catalogue.apps
    beta = reglages.recoit_les_betas()
    return [a for a in catalogue.apps if a.mode != "masque" and (beta or a.mode != "beta")]


# --- Catalogue en ligne : ce qui arrive dans Téléchargements -------------------------------------------------

telech = telechargements.Telechargements()
_imports_refuses: set[tuple[str, float]] = set()  # zips déjà refusés (pour ne pas les relire à chaque passage)


def _importer_catalogue_telecharge() -> None:
    """Un studio-dock-catalogue.zip arrivé dans Téléchargements est importé (sauf avec un dossier partagé)."""
    if reglages.dossier_partage() is not None:
        return
    archive = telech.catalogue()
    if archive is None:
        return
    cle = (str(archive), archive.stat().st_mtime)
    if cle in _imports_refuses:
        return
    try:
        catalogue = telechargements.importer_catalogue(archive)
    except telechargements.ErreurCatalogue as e:
        _imports_refuses.add(cle)
        telech.erreur_catalogue = f"Catalogue illisible, retéléchargez-le ({archive.name} : {e})"
        return
    telech.erreur_catalogue = None
    telech.annuler("catalogue")
    valeurs: dict[str, Any] = {"online_imported": time.strftime("%Y-%m-%d %H:%M")}
    if catalogue.link:
        valeurs["catalogue_link"] = catalogue.link
    reglages.modifier(**valeurs)
    telechargements.retirer(archive)


def _recuperer_telechargements(catalogue: Catalogue) -> None:
    """Apps (et Studio Dock) demandées : leur fichier arrivé dans Téléchargements est installé puis retiré."""
    if source.origine != "online" or installation.a_installer():
        return
    for entree in catalogue.apps:
        if not telech.en_attente(entree.id):
            continue
        trouvee = telech.programme_de(entree)
        if trouvee is None:
            continue
        fichier = trouvee.chemin
        telech.annuler(entree.id)
        if probleme := telechargements.conforme(fichier, entree.size, entree.sha256):
            installeur.signaler(entree, probleme)  # incomplet ou différent : rien n'est installé
            continue
        nom = telechargements.nom_de_base(fichier) + fichier.suffix
        installeur.installer_fichier(entree, fichier, nom, lambda f=fichier: telechargements.retirer(f))
    _recuperer_modele(catalogue)
    if telech.en_attente("studiodock") and miseajour.remplacement_possible():
        trouvee = telech.studio_dock()
        if trouvee and miseajour.version_en_ligne(Catalogue(studiodock={"version": trouvee.version})):
            telech.annuler("studiodock")
            dock = catalogue.studiodock
            if probleme := telechargements.conforme(trouvee.chemin, dock.size, dock.sha256):
                telech.erreur_catalogue = probleme
                return
            miseajour.appliquer(trouvee, pilote.tout_arreter, lambda f=trouvee.chemin: telechargements.retirer(f))


def _recuperer_modele(catalogue: Catalogue) -> None:
    """Modèle demandé (transcription, intervenants) : son archive arrivée dans Téléchargements est vérifiée puis installée."""
    for t in modeles.TYPES.values():
        conf = getattr(catalogue, t.cle)
        if conf is None or not telech.en_attente(t.cle):
            continue
        fichiers = telech.fichiers(conf.file or t.prefixe_telechargement, lambda f: f.suffix.lower() == ".zip")
        if not fichiers:
            continue
        archive = max(fichiers, key=lambda f: f.stat().st_mtime)
        telech.annuler(t.cle)
        if probleme := telechargements.conforme(archive, conf.size, conf.sha256):
            t.signaler(probleme)
            continue
        t.installer(archive, conf.name, conf.version, lambda a=archive: telechargements.retirer(a), "Téléchargements")


def _etat_en_ligne(catalogue: Catalogue) -> dict[str, Any]:
    valeurs = reglages.lire()
    return {
        "published": catalogue.published if source.origine == "online" else None,
        "imported": valeurs.get("online_imported"),
        "link": (catalogue.link if source.origine == "online" else None) or valeurs.get("catalogue_link") or None,
        "waiting": telech.en_attente("catalogue"),
        "error": telech.erreur_catalogue,
        "downloads": str(telechargements.dossier_telechargements()),
    }


@app.get("/api/apps")
async def lister() -> dict[str, Any]:
    await asyncio.to_thread(_importer_catalogue_telecharge)
    catalogue = source.lire()
    await asyncio.to_thread(_recuperer_telechargements, catalogue)
    apps = _visibles(catalogue)
    partage = _partage_lisible()
    a_installer = installation.a_installer()
    if partage is not None and not a_installer:
        await asyncio.to_thread(installeur.installer_les_apps_imposees, apps, partage)
        for t in modeles.TYPES.values():
            await asyncio.to_thread(t.installer_si_besoin, getattr(catalogue, t.cle), partage)
    etats = await pilote.etats(apps)
    if source.origine == "shared" and "seen" not in reglages.lire():
        # Premier catalogue d'équipe vu sur ce poste : rien n'est « nouveau », seules les apps ajoutées ensuite le seront
        reglages.marquer_vues([a.id for a in apps])
    vues = reglages.deja_vues()
    nouvelle = await asyncio.to_thread(miseajour.version_disponible, catalogue, partage,
                                     reglages.recoit_les_betas())
    version_dock = nouvelle.version if nouvelle else (
        miseajour.version_en_ligne(catalogue) if source.origine == "online" else None)
    cartes = await asyncio.to_thread(lambda: [_carte(a, etats[a.id], vues) for a in apps])
    imposees = {a.id for a in apps if a.mode == "auto" and source.origine != "local"}
    return {
        "version": VERSION,
        "platform": PLATEFORME,
        "home": str(home_dir()),
        "catalogue": str(source.chemin),
        "source": source.origine,
        "sharedFolder": str(source.partage) if source.partage else None,
        "sharedOk": partage is not None,
        "error": source.erreur,
        "dock": {"update": version_dock, "canUpdate": miseajour.remplacement_possible(),
                 "waiting": telech.en_attente("studiodock"),
                 "hasNotes": bool(version_dock) and bool(notes.sections(_fichier_notes(None)))},
        "online": _etat_en_ligne(catalogue),
        "canChooseFolder": choisir_dossier is not None,
        "needsInstall": a_installer,
        "catalogueAdmin": reglages.gere_le_catalogue(),
        "order": reglages.ordre(),
        # Première connexion : tutoriel d'accueil, tant qu'il n'a pas été vu ni aucune app installée par la personne.
        # Les apps imposées à l'équipe (mode « auto ») ne comptent pas : Studio Dock les installe d'office dès qu'il
        # voit le dossier partagé, avant même le premier affichage
        "welcome": not reglages.lire().get("welcome_done") and not any(
            c["installed"] and c["state"] != "missing" and c["id"] not in imposees for c in cartes)
        and not _ia_deja_reglee(),
        "apps": cartes,
    }


def _ia_deja_reglee() -> bool:
    """Poste déjà configuré (connexion d'IA enregistrée) : pas de tutoriel, même s'il n'a jamais été marqué vu."""
    try:
        return bool(ia.lire()[0])
    except Exception:  # noqa: BLE001 : fichier illisible, le tutoriel aidera à le refaire
        return False


async def _apres(entree: AppEntry) -> dict[str, Any]:
    etats = await pilote.etats([entree])
    return await asyncio.to_thread(_carte, entree, etats[entree.id], reglages.deja_vues())


@app.get("/api/apps/{app_id}/notes")
async def nouveautes(app_id: str) -> dict[str, Any]:
    """Nouveautés de la mise à jour proposée, et versions précédentes, tirées du CHANGELOG de l'app."""
    entree = _app_ou_404(app_id)
    sections = await asyncio.to_thread(lambda: notes.sections(_fichier_notes(entree)))
    est_installee, version_locale = await asyncio.to_thread(installee, entree)
    disponible = await asyncio.to_thread(_disponible, entree, _partage_lisible())
    return notes.repartir(sections, version_locale if est_installee else None,
                          disponible.version if disponible else None)


@app.get("/api/dock/notes")
async def nouveautes_studio_dock() -> dict[str, Any]:
    """Nouveautés de la version de Studio Dock proposée (dossier partagé ou catalogue en ligne)."""
    catalogue = source.lire()
    nouvelle = await asyncio.to_thread(miseajour.version_disponible, catalogue, _partage_lisible(),
                                     reglages.recoit_les_betas())
    version = nouvelle.version if nouvelle else (
        miseajour.version_en_ligne(catalogue) if source.origine == "online" else None)
    sections = await asyncio.to_thread(lambda: notes.sections(_fichier_notes(None)))
    return notes.repartir(sections, VERSION, version)


@app.post("/api/apps/{app_id}/install")
async def installer(app_id: str, stable: bool = False):
    """Installe ou met à jour l'app depuis le dossier partagé (copie en arrière-plan, progression dans la liste).
    `stable` : revenir d'une version beta à la dernière version stable."""
    entree = _app_ou_404(app_id)
    if installation.a_installer():
        journal.noter(f"Installation de {entree.name} refusée : Studio Dock n'est pas encore dans son dossier.")
        return JSONResponse(status_code=409, content={
            "detail": "Installez d'abord Studio Dock dans votre dossier (Réglages).", "code": "not_installed"})
    if source.origine == "online":
        # Catalogue en ligne : le navigateur télécharge (connexion de l'entreprise), Studio Dock installe ensuite
        if not entree.link:
            return JSONResponse(status_code=409, content={
                "detail": f"Le catalogue n'indique pas où télécharger {entree.name}.", "code": "no_link"})
        telech.attendre(entree.id)
        winapi.ouvrir(entree.link)
        return await _apres(entree)
    try:
        beta = reglages.recoit_les_betas() and not stable
        await asyncio.to_thread(installeur.installer, entree, _partage_lisible(), beta)
    except FileNotFoundError as e:
        journal.noter(f"Installation de {entree.name} impossible : {e}")
        return JSONResponse(status_code=409, content={"detail": str(e), "code": "unavailable"})
    except ErreurAction as e:
        journal.noter(f"Installation de {entree.name} impossible : {e}")
        return _erreur(e)
    journal.noter(f"Installation de {entree.name} lancée.")
    return await _apres(entree)


async def _etat_modele(cle: str) -> dict[str, Any]:
    t = modeles.TYPES[cle]
    catalogue = source.lire()
    await asyncio.to_thread(_recuperer_modele, catalogue)
    return await asyncio.to_thread(t.etat, getattr(catalogue, cle), _partage_lisible(), source.origine, telech.en_attente(cle))


async def _installer_modele(cle: str) -> dict[str, Any]:
    """Installe le modèle maintenant (dossier partagé), ou ouvre son lien de téléchargement (catalogue en ligne)."""
    t = modeles.TYPES[cle]
    catalogue = source.lire()
    conf = getattr(catalogue, cle)
    if conf is None:
        raise HTTPException(409, f"Le catalogue de l'équipe ne propose pas ce modèle ({t.nom_par_defaut.lower()}).")
    if source.origine == "online":
        if not conf.link:
            raise HTTPException(409, f"Le catalogue n'indique pas où télécharger ce modèle ({conf.name}).")
        telech.attendre(cle)
        winapi.ouvrir(conf.link)
    else:
        archive = await asyncio.to_thread(modeles.dans_partage, conf, _partage_lisible())
        if archive is None:
            raise HTTPException(409, f"Aucune archive .zip dans le sous-dossier « {conf.source} » du dossier partagé.")
        t.oublier_erreur()
        t.installer(archive, conf.name, modeles.version_de(archive))
    return await _etat_modele(cle)


@app.get("/api/transcription")
async def etat_transcription() -> dict[str, Any]:
    """Modèle de transcription de l'équipe : proposé par le catalogue ? installé sur ce poste ? (Réglages › Modèles d'IA)"""
    return await _etat_modele("transcription")


@app.post("/api/transcription/install")
async def installer_transcription() -> dict[str, Any]:
    return await _installer_modele("transcription")


@app.post("/api/transcription/cancel-download")
async def annuler_transcription() -> dict[str, Any]:
    telech.annuler("transcription")
    return await _etat_modele("transcription")


@app.get("/api/intervenants")
async def etat_intervenants() -> dict[str, Any]:
    """Modèle d'identification des intervenants (pyannote) de l'équipe : même fonctionnement que la transcription."""
    return await _etat_modele("intervenants")


@app.post("/api/intervenants/install")
async def installer_intervenants() -> dict[str, Any]:
    return await _installer_modele("intervenants")


@app.post("/api/intervenants/cancel-download")
async def annuler_intervenants() -> dict[str, Any]:
    telech.annuler("intervenants")
    return await _etat_modele("intervenants")


@app.post("/api/apps/{app_id}/cancel-download")
async def annuler_telechargement(app_id: str):
    entree = _app_ou_404(app_id)
    telech.annuler(entree.id)
    return await _apres(entree)


@app.post("/api/catalogue/check")
async def verifier_catalogue():
    """Ouvre le lien du catalogue en ligne dans le navigateur ; le zip téléchargé sera importé tout seul."""
    catalogue = source.lire()
    lien = _etat_en_ligne(catalogue)["link"]
    if not lien:
        raise HTTPException(409, "Indiquez d'abord le lien du catalogue de l'équipe (Réglages).")
    telech.attendre("catalogue")
    winapi.ouvrir(lien)
    return {"ok": True}


@app.post("/api/catalogue/cancel")
async def annuler_catalogue():
    telech.annuler("catalogue")
    return {"ok": True}


class Dossier(BaseModel):
    folder: str


class Fabrication(BaseModel):
    folder: str
    links: dict[str, str] = {}
    studiodockLink: str = ""
    catalogueLink: str = ""
    transcriptionLink: str = ""
    intervenantsLink: str = ""


def _dossier_preparation(brut: str) -> Path:
    dossier = reglages.developper(brut)
    if dossier is None or not (dossier / "catalogue.json").is_file():
        raise HTTPException(409, "Ce dossier ne contient pas de catalogue.json.")
    return dossier


def _public(etat: dict) -> dict:
    """Sans les chemins internes (clés « _ »)."""
    nettoyer = lambda d: {k: v for k, v in d.items() if not k.startswith("_")}  # noqa: E731
    return {**etat, "apps": [nettoyer(a) for a in etat["apps"]], "studiodock": nettoyer(etat["studiodock"]),
            "transcription": nettoyer(etat["transcription"]) if etat.get("transcription") else None,
            "intervenants": nettoyer(etat["intervenants"]) if etat.get("intervenants") else None}


@app.post("/api/admin/catalogue")
async def lire_preparation(corps: Dossier):
    """Préparer le catalogue : versions trouvées dans le dossier de préparation, liens déjà saisis."""
    dossier = _dossier_preparation(corps.folder)
    try:
        etat = await asyncio.to_thread(telechargements.preparer, dossier)
    except (OSError, ValueError) as e:
        raise HTTPException(409, f"catalogue.json : {getattr(e, 'args', [e])[0] if isinstance(e, OSError) else e}") from e
    reglages.modifier(prepare_folder=str(dossier))
    return {**_public(etat), "folder": str(dossier)}


@app.post("/api/admin/catalogue/build")
async def fabriquer_catalogue(corps: Fabrication):
    """Écrit versions et liens dans catalogue.json et fabrique studio-dock-catalogue.zip, prêt à mettre en ligne."""
    dossier = _dossier_preparation(corps.folder)
    try:
        archive = await asyncio.to_thread(telechargements.fabriquer, dossier, corps.links, corps.studiodockLink,
                                          corps.catalogueLink, corps.transcriptionLink, corps.intervenantsLink)
        etat = await asyncio.to_thread(telechargements.preparer, dossier)
    except (OSError, ValueError) as e:
        raise HTTPException(409, f"Fabrication impossible : {e}") from e
    return {**_public(etat), "folder": str(dossier), "zip": str(archive)}


@app.post("/api/admin/catalogue/show")
async def montrer_preparation(corps: Dossier):
    dossier = _dossier_preparation(corps.folder)
    winapi.ouvrir(str(dossier))
    return {"ok": True}


@app.post("/api/apps/{app_id}/uninstall")
async def retirer(app_id: str):
    entree = _app_ou_404(app_id)
    if entree.mode == "auto" and source.origine != "local":
        return JSONResponse(status_code=409, content={
            "detail": f"{entree.name} est installée pour toute l'équipe : elle ne peut pas être retirée.", "code": "auto"})
    try:
        await asyncio.to_thread(installeur.retirer, entree)
    except (ValueError, ErreurAction) as e:
        return JSONResponse(status_code=409, content={"detail": getattr(e, "message", str(e)), "code": "unsupported"})
    return await _apres(entree)


class Vues(BaseModel):
    ids: list[str]


@app.post("/api/seen")
async def vues(corps: Vues):
    reglages.marquer_vues(corps.ids)
    return {"ok": True}


class Ordre(BaseModel):
    ids: list[Annotated[str, Field(max_length=200)]] = Field(max_length=500)


@app.put("/api/order")
async def ranger_les_apps(corps: Ordre):
    """Ordre des cartes de « Mes applications » sur ce poste ; une liste vide rétablit l'ordre du catalogue."""
    return {"order": reglages.ranger(corps.ids)}


class Reglages(BaseModel):
    shared_folder: str | None = None
    catalogue_link: str | None = None
    welcome_done: bool | None = None  # tutoriel d'accueil vu (False : le revoir)
    catalogue_admin: bool | None = None  # ce poste tient le catalogue : onglet « Préparer pour l'équipe »
    beta: bool | None = None  # ce poste reçoit les versions beta (apps « beta », exe « -beta »)


@app.get("/api/settings")
async def lire_reglages():
    valeurs = reglages.lire()
    partage = reglages.dossier_partage()
    return {
        "shared_folder": valeurs.get("shared_folder") or "",
        "resolved": str(partage) if partage else None,
        "reachable": partage_accessible(partage),
        "hasCatalogue": bool(partage) and partage_accessible(partage) and (partage / "catalogue.json").is_file(),
        "home": str(home_dir()),
        "canChooseFolder": choisir_dossier is not None,
        "install": _etat_installation(),
        "catalogue_link": valeurs.get("catalogue_link") or "",
        "prepare_folder": valeurs.get("prepare_folder") or "",
        "catalogue_admin": reglages.gere_le_catalogue(),
        "beta": reglages.recoit_les_betas(),
        "downloads": str(telechargements.dossier_telechargements()),
    }


def _etat_installation() -> dict[str, Any]:
    choisi = dossier_installation_choisi()
    return {
        "available": installation.disponible(),
        "installed": installation.est_installe(),
        "folder": str(choisi) if choisi else None,
        "suggested": str(installation.dossier_propose()),
        "running": str(exe_dir()) if exe_dir() else None,
    }


def _partage_detecte() -> Path | None:
    """Exe lancé depuis le sous-dossier StudioDock du dossier partagé : celui-ci, s'il a un catalogue."""
    dossier = exe_dir()
    if dossier is None:
        return None
    for candidat in (dossier, dossier.parent):
        if (candidat / "catalogue.json").is_file():
            return candidat
    return None


class Installation(BaseModel):
    folder: str


@app.put("/api/settings/install")
async def installer_studio_dock(corps: Installation):
    """Installe Studio Dock dans le dossier choisi (ou l'y déplace avec les apps), puis redémarre depuis celui-ci."""
    if not installation.disponible():
        raise HTTPException(409, "Le dossier d'installation se choisit dans la version Windows de Studio Dock.")
    dossier = reglages.developper(corps.folder)
    if dossier is None:
        raise HTTPException(400, "Indiquez un dossier.")
    detecte = _partage_detecte()
    partage = reglages.dossier_partage() or detecte
    try:
        installation.verifier(dossier, partage)
    except installation.ErreurInstallation as e:
        raise HTTPException(409, str(e)) from e
    ancien = dossier_installation_choisi()
    if ancien is None and exe_dir() is not None and installation.meme(dossier, exe_dir()):
        # Exe déjà posé dans le dossier autorisé (premier lancement) : il y reste, sans copie ni redémarrage
        reglages.modifier(install_folder=str(dossier))
        raccourci = await asyncio.to_thread(installation.creer_raccourci, Path(sys.executable))
        return {"ok": True, "restarting": False, "folder": str(dossier), "shortcut": raccourci}
    # Apps déjà installées : dans l'ancien dossier choisi, ou (version 0.1) à côté de l'exe hors du partage
    source_apps = ancien
    if source_apps is None and exe_dir() is not None and (exe_dir() / "apps").is_dir() \
            and not (partage and installation.dedans(exe_dir(), partage)):
        source_apps = exe_dir()
    pilote.tout_arreter()
    try:
        exe = await asyncio.to_thread(installation.installer, dossier, Path(sys.executable), source_apps)
    except installation.ErreurInstallation as e:
        raise HTTPException(409, str(e)) from e
    valeurs: dict[str, Any] = {"install_folder": str(dossier)}
    if detecte is not None and not reglages.locaux().get("shared_folder"):
        valeurs["shared_folder"] = str(detecte)  # premier lancement depuis le partage : il est retenu
    reglages.modifier(**valeurs)
    raccourci = await asyncio.to_thread(installation.creer_raccourci, exe)
    a_nettoyer = ancien if ancien is not None and not installation.meme(ancien, dossier) else None
    installation.redemarrer(exe, a_nettoyer, pilote.tout_arreter)
    return {"ok": True, "restarting": True, "folder": str(dossier), "shortcut": raccourci}


@app.put("/api/settings")
async def modifier_reglages(corps: Reglages):
    valeurs: dict[str, Any] = {}
    if corps.shared_folder is not None:
        valeurs["shared_folder"] = corps.shared_folder.strip() or None
    if corps.catalogue_link is not None:
        valeurs["catalogue_link"] = corps.catalogue_link.strip() or None
    if corps.catalogue_admin is not None:
        valeurs["catalogue_admin"] = corps.catalogue_admin
    if corps.beta is not None:
        valeurs["beta"] = corps.beta
    if corps.welcome_done is not None:
        valeurs["welcome_done"] = True if corps.welcome_done else None
    reglages.modifier(**valeurs)
    _cache_partage.clear()
    return await lire_reglages()


@app.post("/api/settings/choose-folder")
async def choisir():
    if choisir_dossier is None:
        raise HTTPException(409, "Sélecteur indisponible : saisissez le chemin du dossier.")
    chemin = await asyncio.to_thread(choisir_dossier)
    return {"path": chemin}


@app.post("/api/dock/update")
async def mettre_a_jour_studio_dock():
    catalogue = source.lire()
    if source.origine == "online":
        if not catalogue.studiodock.link:
            raise HTTPException(409, "Le catalogue n'indique pas où télécharger Studio Dock.")
        telech.attendre("studiodock")
        winapi.ouvrir(catalogue.studiodock.link)
        return {"ok": True, "restarting": False, "waiting": True}
    nouvelle = miseajour.version_disponible(catalogue, _partage_lisible(), reglages.recoit_les_betas())
    if nouvelle is None:
        raise HTTPException(409, "Aucune version plus récente de Studio Dock dans le dossier partagé.")
    if not miseajour.remplacement_possible():
        winapi.ouvrir(str(nouvelle.chemin.parent))
        return {"ok": True, "restarting": False}
    try:
        miseajour.appliquer(nouvelle, pilote.tout_arreter)
    except OSError as e:
        raise HTTPException(409, f"Mise à jour impossible : {e}") from e
    return {"ok": True, "restarting": True, "version": nouvelle.version}


def _erreur(e: ErreurAction) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": e.message, "code": e.code})


@app.post("/api/apps/{app_id}/launch")
async def lancer(app_id: str):
    entree = _app_ou_404(app_id)
    try:
        pilote.lancer(entree)
    except ErreurAction as e:
        return _erreur(e)
    return await _apres(entree)


@app.post("/api/window/minimize")
async def reduire():
    """Fermeture demandée avec des apps ouvertes : Studio Dock passe dans la barre des tâches, les apps continuent."""
    if reduire_fenetre is None:
        return _erreur(ErreurAction("no_window", "Pas de fenêtre à réduire."))
    await asyncio.to_thread(reduire_fenetre)
    return {"ok": True}


@app.post("/api/window/show")
async def afficher():
    """Studio Dock relancé alors qu'il tourne déjà : sa fenêtre revient au premier plan (pas de navigateur)."""
    if afficher_fenetre is None:
        return _erreur(ErreurAction("no_window", "Pas de fenêtre à afficher."))
    await asyncio.to_thread(afficher_fenetre)
    return {"ok": True}


@app.post("/api/window/close")
async def fermer():
    """Fermeture confirmée : la fenêtre se ferme, puis Studio Dock arrête les apps qu'il a lancées."""
    if fermer_fenetre is None:
        return _erreur(ErreurAction("no_window", "Pas de fenêtre à fermer."))
    await asyncio.to_thread(fermer_fenetre)
    return {"ok": True}


@app.post("/api/apps/{app_id}/stop")
async def arreter(app_id: str):
    entree = _app_ou_404(app_id)
    try:
        pilote.arreter(entree)
    except ErreurAction as e:
        return _erreur(e)
    return await _apres(entree)


@app.post("/api/apps/{app_id}/open")
async def ouvrir(app_id: str):
    entree = _app_ou_404(app_id)
    try:
        pilote.ouvrir(entree)
    except ErreurAction as e:
        return _erreur(e)
    return {"ok": True}


@app.post("/api/apps/{app_id}/dismiss")
async def effacer(app_id: str):
    entree = _app_ou_404(app_id)
    pilote.effacer_erreur(entree)
    installeur.oublier_erreur(entree.id)
    return await _apres(entree)


@app.post("/api/apps/{app_id}/folder")
async def dossier(app_id: str):
    """Ouvre le dossier où se trouve (ou doit être déposé) l'exe de l'app."""
    entree = _app_ou_404(app_id)
    etat = (await pilote.etats([entree]))[entree.id]
    cible = etat.get("folder")
    if not cible:
        raise HTTPException(404, f"Pas de dossier connu pour {entree.name}.")
    Path(cible).mkdir(parents=True, exist_ok=True)
    winapi.ouvrir(cible)
    return {"ok": True, "folder": cible}


@app.post("/api/open-folder/{nom}")
async def ouvrir_dossier(nom: str):
    dossiers = {"home": home_dir(), "logs": logs_dir()}
    if source.partage and partage_accessible(source.partage):
        dossiers["shared"] = source.partage
    if nom not in dossiers:
        raise HTTPException(404, "Dossier inaccessible.")
    dossiers[nom].mkdir(parents=True, exist_ok=True)
    winapi.ouvrir(str(dossiers[nom]))
    return {"ok": True}


class Lien(BaseModel):
    url: str


@app.post("/api/open-link")
async def ouvrir_lien(lien: Lien):
    """Lien d'une fiche : ouvert dans le navigateur par défaut, pas dans la fenêtre de Studio Dock."""
    if not lien.url.startswith(("http://", "https://")):
        raise HTTPException(400, "Seules les adresses http(s) sont acceptées.")
    winapi.ouvrir(lien.url)
    return {"ok": True}


@app.get("/api/apps/{app_id}/icon")
async def icone(app_id: str):
    chemin = fichier_icone(_app_ou_404(app_id), source.partage)
    if not chemin:
        raise HTTPException(404)
    return FileResponse(chemin, headers={"Cache-Control": "no-cache"})


# --- Modèles d'IA communs aux apps (routes_ia.py) ------------------------------------------------------------

def _apps_ia() -> list[dict[str, Any]]:
    """Apps du catalogue qui utilisent l'IA : chacune peut recevoir son modèle."""
    return [{"id": a.id, "name": a.name, "installed": installee(a)[0],
             "iconUrl": f"/api/apps/{a.id}/icon" if fichier_icone(a, source.partage) else None}
            for a in _visibles(source.lire()) if a.ai]


routes_ia.apps_ia = _apps_ia
app.include_router(routes_ia.router)
app.include_router(routes_edition.router)


def _dossier_interface() -> Path:
    if autre := os.getenv("FRONTEND_DIST"):
        return Path(autre)
    if EMPAQUETE:
        return resources_dir() / "frontend_dist"
    return REPO_DIR / "frontend" / "dist"


INTERFACE = _dossier_interface()

if (INTERFACE / "index.html").is_file():
    if (INTERFACE / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=INTERFACE / "assets"), name="assets")

    @app.get("/{chemin:path}", include_in_schema=False)
    async def interface(chemin: str):
        if chemin.startswith("api/"):
            raise HTTPException(404)
        fichier = (INTERFACE / chemin).resolve()
        if chemin and fichier.is_file() and INTERFACE.resolve() in fichier.parents:
            return FileResponse(fichier)
        return FileResponse(INTERFACE / "index.html", headers={"Cache-Control": "no-cache"})

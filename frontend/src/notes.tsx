import React from 'react';
import { api } from './api';
import type { AppNotes, DockApp, ReleaseNotes } from './types';
import { AppIcon, IconChevron } from './ui';

/* Nouveautés d'une mise à jour, tirées du CHANGELOG.md déposé à côté des versions de l'app.
   Le texte est affiché tel quel : seuls `code` et **gras** sont mis en forme, jamais de HTML. */

const inline = (text: string): React.ReactNode[] =>
  text.split(/(`[^`]+`|\*\*[^*]+\*\*)/g).filter(Boolean).map((part, i) =>
    part.startsWith('`') && part.endsWith('`') && part.length > 2
      ? <code key={i} className="rounded bg-surface-2 px-1 font-mono text-[13px]">{part.slice(1, -1)}</code>
      : part.startsWith('**') && part.endsWith('**') && part.length > 4
        ? <strong key={i} className="font-semibold text-ink">{part.slice(2, -2)}</strong>
        : part);

/** Couleur de la pastille d'un groupe : l'état a toujours aussi son mot. */
const tone = (title: string) => {
  const t = title.toLowerCase();
  if (/ajout|nouv|added/.test(t)) return 'bg-success-soft text-success-text';
  if (/corrig|fixed|correct/.test(t)) return 'bg-warning-soft text-warning-text';
  if (/supprim|retir|removed/.test(t)) return 'bg-danger-soft text-danger-text';
  return 'bg-accent-soft text-accent-ink';
};

const formatDate = (date: string | null) => {
  const m = date?.match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (!m) return date;
  return new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3])).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' });
};

const Release: React.FC<{ release: ReleaseNotes; level?: 'h3' | 'h4' }> = ({ release, level = 'h3' }) => {
  const Title = level;
  return (
    <div className="flex flex-col gap-2.5">
      <div className="flex flex-wrap items-baseline gap-x-2.5">
        <Title className="m-0 text-base font-bold text-ink">Version {release.version}</Title>
        {release.date && <span className="text-[13px] text-ink-subtle">{formatDate(release.date)}</span>}
      </div>
      {release.groups.map((g, i) => (
        <div key={i} className="flex flex-col gap-1.5">
          {g.title && <span className={`self-start rounded-full px-2.5 py-0.5 text-xs font-medium ${tone(g.title)}`}>{g.title}</span>}
          <ul className="m-0 flex list-disc flex-col gap-1.5 pl-5 text-sm leading-5 text-ink-body marker:text-ink-subtle">
            {g.items.map((item, j) => <li key={j}>{inline(item)}</li>)}
          </ul>
        </div>
      ))}
    </div>
  );
};

export const ReleaseList: React.FC<{ releases: ReleaseNotes[]; level?: 'h3' | 'h4' }> = ({ releases, level }) => (
  <div className="flex flex-col gap-5">
    {releases.map((r, i) => (
      <React.Fragment key={r.version}>
        {i > 0 && <hr className="m-0 h-px border-0 bg-line" />}
        <Release release={r} level={level} />
      </React.Fragment>
    ))}
  </div>
);

const span = (notes: AppNotes) => {
  const versions = notes.news.map((r) => r.version).reverse();
  if (versions.length <= 1) return null;
  return `${versions.slice(0, -1).join(', ')} et ${versions[versions.length - 1]}`;
};

/** Ce qui est demandé à la fenêtre : une app de la suite, ou Studio Dock lui-même. */
export type NotesTarget = { app: DockApp } | { dock: string };

/** Fenêtre « Nouveautés de … » : versions entre celle installée et celle proposée, puis Plus tard / Mettre à jour. */
export const NotesDialog: React.FC<{ target: NotesTarget; onClose: () => void; onUpdate: (() => void) | null; updateLabel?: string }> = ({ target, onClose, onUpdate, updateLabel }) => {
  const [notes, setNotes] = React.useState<AppNotes | null>(null);
  const [error, setError] = React.useState(false);
  const box = React.useRef<HTMLDivElement>(null);
  const later = React.useRef<HTMLButtonElement>(null);
  const closeRef = React.useRef(onClose);
  closeRef.current = onClose;
  const name = 'app' in target ? target.app.name : 'Studio Dock';
  const id = 'app' in target ? target.app.id : null;

  React.useEffect(() => {
    (id ? api.notes(id) : api.dockNotes()).then(setNotes).catch(() => setError(true));
  }, [id]);

  React.useEffect(() => {
    const before = document.activeElement as HTMLElement | null;
    later.current?.focus();
    const key = (e: KeyboardEvent) => {
      if (e.key === 'Escape') { e.preventDefault(); closeRef.current(); }
      if (e.key === 'Tab' && box.current) {
        const items = box.current.querySelectorAll<HTMLElement>('button, summary, [tabindex="0"]');
        const first = items[0];
        const last = items[items.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    };
    document.addEventListener('keydown', key);
    return () => { document.removeEventListener('keydown', key); before?.focus?.(); };
  }, []);

  const available = notes?.available ?? ('app' in target ? target.app.availableVersion : target.dock);
  const several = notes && span(notes);
  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-[rgba(10,16,40,0.55)] p-4 sm:pt-16"
      onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <div ref={box} role="dialog" aria-modal="true" aria-labelledby="nouveautes-titre"
        className="flex max-h-[calc(100vh-6rem)] w-full max-w-[560px] flex-col overflow-hidden rounded-lg border border-line bg-surface shadow-xl">
        <div className="flex items-start gap-3.5 border-b border-line px-6 pb-4 pt-5">
          {'app' in target && <AppIcon app={target.app} size={40} />}
          <div className="flex min-w-0 flex-grow flex-col gap-1">
            <h2 id="nouveautes-titre" className="m-0 text-[19px] font-bold text-ink">Nouveautés de {name}</h2>
            {notes && (
              <p className="m-0 text-sm text-ink-muted">
                {notes.installed ? `Vous avez la ${notes.installed}. ` : ''}
                {several ? `La mise à jour apporte les versions ${several}.` : `Version ${available}.`}
              </p>
            )}
          </div>
        </div>
        <div tabIndex={0} aria-label={`Nouveautés de ${name}`} className="flex-1 overflow-y-auto px-6 py-5 outline-offset-[-2px]">
          {error ? (
            <p role="alert" className="m-0 text-sm text-danger-text">Impossible de lire les nouveautés pour le moment.</p>
          ) : !notes ? (
            <p className="m-0 text-sm text-ink-muted">Chargement…</p>
          ) : notes.news.length ? (
            <ReleaseList releases={notes.news} />
          ) : (
            <p className="m-0 text-sm text-ink-muted">Le CHANGELOG ne décrit pas encore la version {available}.</p>
          )}
        </div>
        <div className="flex flex-wrap justify-end gap-2 border-t border-line bg-surface-2 px-6 py-4">
          <button ref={later} type="button" onClick={onClose}
            className="flex h-11 items-center rounded border border-line-strong bg-surface px-4 text-sm font-medium text-ink-body hover:bg-surface-3">
            {onUpdate ? 'Plus tard' : 'Fermer'}
          </button>
          {onUpdate && (
            <button type="button" onClick={() => { onClose(); onUpdate(); }}
              className="flex h-11 items-center rounded border-0 bg-primary px-4 text-sm font-medium text-primary-on hover:bg-primary-hover">
              {updateLabel ?? `Mettre à jour · ${available}`}
            </button>
          )}
        </div>
      </div>
    </div>
  );
};

/** Fiche de l'app : « Nouveautés » de la mise à jour proposée, ou l'historique des versions replié. */
export const AppNotesSection: React.FC<{ app: DockApp }> = ({ app }) => {
  const [notes, setNotes] = React.useState<AppNotes | null>(null);
  React.useEffect(() => {
    if (!app.hasNotes) { setNotes(null); return; }
    api.notes(app.id).then(setNotes).catch(() => setNotes(null));
  }, [app.id, app.hasNotes, app.version, app.availableVersion]);
  if (!notes || (!notes.news.length && !notes.previous.length)) return null;

  const history = (title: string) => notes.previous.length > 0 && (
    <details className="group rounded-lg border border-line bg-surface-2 px-5 py-3.5">
      <summary className="flex min-h-8 cursor-pointer list-none items-center justify-between gap-2 text-[15px] font-medium text-ink-body [&::-webkit-details-marker]:hidden">
        {title}
        <IconChevron className="rotate-90 transition-transform group-open:-rotate-90" />
      </summary>
      <div className="mt-4"><ReleaseList releases={notes.previous} level="h4" /></div>
    </details>
  );

  if (!notes.news.length || !app.update) {
    return history('Historique des versions');
  }
  return (
    <div className="flex flex-col gap-3">
      <section className="flex flex-col gap-3.5 rounded-lg border-[1.5px] border-accent bg-surface px-6 py-5">
        <div className="flex flex-wrap items-baseline gap-x-2.5 gap-y-1">
          <h2 className="m-0 text-[21px] font-bold text-ink">Nouveautés</h2>
          <span className="rounded-full bg-accent-soft px-2.5 py-0.5 text-xs font-medium text-accent-ink">Dans la mise à jour</span>
        </div>
        {notes.installed && <p className="m-0 text-sm text-ink-muted">Ce que la mise à jour vous apporte depuis votre version {notes.installed}.</p>}
        <ReleaseList releases={notes.news} />
      </section>
      {history('Versions précédentes')}
    </div>
  );
};

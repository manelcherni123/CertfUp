import { HttpErrorResponse } from '@angular/common/http';

import { ApiErrorBody } from '../models/models';

export const NR = 'Non renseigné';

export const DOMAINES: { code: string; label: string; icon: string }[] = [
  { code: 'cloud', label: 'Cloud', icon: 'cloud' },
  { code: 'ia_data', label: 'IA et Data', icon: 'neurology' },
  { code: 'securite', label: 'Cybersécurité', icon: 'shield_lock' },
  { code: 'reseaux', label: 'Réseaux', icon: 'lan' },
  { code: 'developpement', label: 'Développement logiciel', icon: 'code_blocks' },
  { code: 'devops', label: 'DevOps et automatisation', icon: 'all_inclusive' },
  { code: 'bases_de_donnees', label: 'Bases de données', icon: 'database' },
  { code: 'gestion_projet', label: 'Gestion de projet', icon: 'view_kanban' },
  { code: 'administration_systeme', label: 'Administration système', icon: 'terminal' },
  { code: 'gouvernance', label: 'Management, audit et gouvernance des SI', icon: 'gavel' },
  { code: 'stockage', label: 'Stockage', icon: 'hard_drive' },
  { code: 'telecom', label: 'Télécommunications', icon: 'cell_tower' },
];
export const DOMAIN_MAP = Object.fromEntries(DOMAINES.map((d) => [d.code, d]));
export const domainIcon = (code: string) => DOMAIN_MAP[code]?.icon ?? 'workspace_premium';
export const domainLabel = (code: string) => DOMAIN_MAP[code]?.label ?? code;

export const NIVEAUX_ETUDE = [
  { code: 'cp1', label: 'Cycle préparatoire 1' },
  { code: 'cp2', label: 'Cycle préparatoire 2' },
  { code: 'ing1', label: 'Ingénieur 1' },
  { code: 'ing2', label: 'Ingénieur 2' },
  { code: 'ing3', label: 'Ingénieur 3' },
  { code: 'autre', label: 'Autre' },
];

export const FILIERES = [
  { code: 'cycle_prepa', label: 'Cycle préparatoire' },
  { code: 'genie_logiciel', label: "Génie logiciel et systèmes d'information" },
  { code: 'data_science', label: 'Data Science et ingénierie' },
  { code: 'mobile_embarque', label: 'Développement mobile et systèmes embarqués' },
  { code: 'telecom', label: 'Télécommunications (Radio et réseaux cœur)' },
  { code: 'autre', label: 'Autre' },
];

export const PROFILE_FIELD_LABELS: Record<string, string> = {
  niveau_etude: "Niveau d'étude",
  filiere: 'Filière',
  centres_interet: "Centres d'intérêt",
  objectifs_carriere: 'Objectifs de carrière',
};

export const JOURS = ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche'];
export const JOURS_COURTS = ['Lun', 'Mar', 'Mer', 'Jeu', 'Ven', 'Sam', 'Dim'];

export function labelOf(list: { code: string; label: string }[], code: string | null | undefined): string {
  return list.find((i) => i.code === code)?.label ?? '';
}

export function formatMinutes(min: number | null | undefined): string {
  if (min === null || min === undefined) return NR;
  if (min < 60) return `${min} min`;
  const h = Math.floor(min / 60);
  const m = min % 60;
  return m ? `${h} h ${String(m).padStart(2, '0')}` : `${h} h`;
}

export function formatAmount(value: string | null, devise: string | null): string {
  if (value === null || value === undefined) return NR;
  const n = Number(value);
  return `${n.toLocaleString('fr-FR', { minimumFractionDigits: n % 1 ? 2 : 0 })} ${devise ?? ''}`.trim();
}

export function triState(value: boolean | null | undefined): string {
  if (value === null || value === undefined) return NR;
  return value ? 'Oui' : 'Non';
}

export function formatDate(value: string | null | undefined, opts: Intl.DateTimeFormatOptions = { day: 'numeric', month: 'long', year: 'numeric' }): string {
  if (!value) return NR;
  const d = value.length === 10 ? new Date(value + 'T00:00:00') : new Date(value);
  return d.toLocaleDateString('fr-FR', opts);
}

export function isoDate(d: Date): string {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${y}-${m}-${day}`;
}

export function initials(first?: string, last?: string): string {
  return `${(first ?? '').trim().charAt(0)}${(last ?? '').trim().charAt(0)}`.toUpperCase() || '?';
}

/** Extracts a readable French message from a DRF error response. */
export function apiError(err: unknown, fallback = "Une erreur est survenue. Réessayez dans un instant."): string {
  const http = err as HttpErrorResponse;
  if (http?.status === 0) return 'Le serveur est injoignable. Vérifiez que le backend est démarré.';
  const body = http?.error as ApiErrorBody | string | undefined;
  if (!body || typeof body === 'string') {
    if (http?.status === 403) return "Vous n'avez pas les droits nécessaires pour cette action.";
    if (http?.status === 404) return "L'élément demandé est introuvable.";
    return fallback;
  }
  if (typeof body.detail === 'string' && body.detail) return body.detail;
  for (const key of Object.keys(body)) {
    const value = body[key];
    if (Array.isArray(value) && value.length) {
      const first = value[0];
      if (typeof first === 'string') return first;
      if (first && typeof first === 'object') {
        const inner = Object.values(first as Record<string, unknown>)[0];
        if (Array.isArray(inner) && typeof inner[0] === 'string') return inner[0];
      }
    }
    if (typeof value === 'string' && value) return value;
  }
  return fallback;
}

/** Maps DRF field errors to { field: message }. */
export function fieldErrors(err: unknown): Record<string, string> {
  const body = (err as HttpErrorResponse)?.error;
  const out: Record<string, string> = {};
  if (body && typeof body === 'object') {
    for (const [key, value] of Object.entries(body as Record<string, unknown>)) {
      if (Array.isArray(value) && typeof value[0] === 'string') out[key] = value[0];
      else if (typeof value === 'string' && key !== 'detail') out[key] = value;
    }
  }
  return out;
}

export function hashString(text: string): number {
  let h = 2166136261;
  for (let i = 0; i < text.length; i++) {
    h ^= text.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

/** "70.00" -> "70", "33.33" -> "33,3" (French format). */
export function formatPct(value: string | number | null | undefined): string {
  if (value === null || value === undefined || value === '') return '—';
  return Number(value).toLocaleString('fr-FR', { maximumFractionDigits: 1 });
}

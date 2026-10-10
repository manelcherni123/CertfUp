export interface User {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  role: 'student' | 'admin';
  niveau_etude: string;
  filiere: string;
  centres_interet: string[];
  objectifs_carriere: string;
}

export interface LoginResponse {
  access: string;
  refresh: string;
  user: User;
}

export interface ProfilePayload {
  email?: string;
  first_name?: string;
  last_name?: string;
  niveau_etude?: string;
  filiere?: string;
  centres_interet?: string[];
  objectifs_carriere?: string;
}

export interface ChangePasswordPayload {
  old_password: string;
  new_password: string;
  new_password_confirm: string;
}

export interface Paginated<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface CertificationSummary {
  id: number;
  code: string;
  nom: string;
  fournisseur: string;
  domaine: string;
  domaine_label: string;
  niveau: string;
  niveau_label: string;
  duree_preparation_heures: number;
  duree_examen_minutes: number | null;
  prix: string;
  devise: string;
  incluse_bourse: boolean;
  est_active: boolean;
  a_examen_blanc: boolean;
  dans_mon_parcours: boolean;
}

export interface CertificationDetail extends CertificationSummary {
  description: string;
  competences: string[];
  prerequis: string[];
  debouches: string[];
}

export interface CertificationPayload {
  code: string;
  nom: string;
  fournisseur: string;
  domaine: string;
  niveau: string;
  description: string;
  competences: string[];
  prerequis?: string[];
  debouches?: string[];
  duree_preparation_heures: number;
  duree_examen_minutes?: number | null;
  prix: string;
  devise: string;
  incluse_bourse: boolean;
  est_active: boolean;
}

export type StatutParcours = 'en_cours' | 'obtenue' | 'abandonnee';

export interface JourneyItem {
  id: number;
  statut: StatutParcours;
  statut_label: string;
  ajoutee_le: string;
  certification: CertificationSummary;
}

export interface OptionRead {
  id: number;
  texte: string;
  est_correcte: boolean;
  position: number;
}

export interface QuestionRead {
  id: number;
  texte: string;
  theme: string;
  explication: string;
  position: number;
  options: OptionRead[];
}

export interface MockExamSummary {
  id: number;
  certification: { id: number; code: string; nom: string };
  titre: string;
  duree_minutes: number;
  note_reussite: number;
  nb_questions: number;
  updated_at: string;
}

export interface MockExamDetail extends MockExamSummary {
  questions: QuestionRead[];
  created_at: string;
}

export interface ExamPayload {
  certification_id: number;
  titre: string;
  duree_minutes: number;
  note_reussite: number;
  questions: {
    texte: string;
    theme: string;
    explication: string;
    options: { texte: string; est_correcte: boolean }[];
  }[];
}

export interface ApiError {
  detail?: string;
  [field: string]: string | string[] | undefined;
}

export function firstErrorMessage(err: unknown, fallback: string): string {
  const body = (err as { error?: ApiError })?.error;
  if (!body) return fallback;
  if (typeof body.detail === 'string' && body.detail) return body.detail;
  const firstKey = Object.keys(body)[0];
  if (!firstKey) return fallback;
  const value = body[firstKey];
  if (Array.isArray(value) && value.length) return value[0];
  return typeof value === 'string' && value ? value : fallback;
}

export function formatPrice(prix: string, devise: string): string {
  const value = Number(prix);
  if (!value) return 'Gratuite';
  return `${value.toLocaleString('fr-FR')} ${devise}`;
}

export function formatHeures(heures: number): string {
  const weeks = heures / 10;
  if (weeks < 1) return `${heures} h`;
  if (weeks < 4) return `≈ ${Math.round(weeks)} sem. (${heures} h)`;
  return `${heures} h`;
}
// Types mirroring the Django REST API (backend/*/serializers.py).

export type Role = 'student' | 'admin';

export interface User {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  role: Role;
  role_label: string;
  niveau_etude: string;
  filiere: string;
  centres_interet: string[];
  objectifs_carriere: string;
  competences: string[];
  avatar_style: number;
  date_joined: string;
  profil_manquants: string[];
}

export interface LoginResponse {
  access: string;
  refresh: string;
  user: User | null;
}

export interface Paginated<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export type StatutVerification = 'verifie' | 'partiel' | 'admin' | 'non_verifie' | 'hors_catalogue';
export type StatutParcours = 'en_cours' | 'obtenue' | 'abandonnee';

export interface CertificationSummary {
  id: number;
  code: string;
  code_examen: string | null;
  nom: string;
  fournisseur: string;
  domaine: string;
  domaine_label: string;
  sous_domaine: string | null;
  niveau: string | null;
  niveau_label: string | null;
  duree_preparation_heures: number | null;
  duree_preparation_semaines: number | null;
  duree_examen_minutes: number | null;
  valeur_indicative: string | null;
  devise: string | null;
  incluse_frais_tekup: boolean | null;
  incluse_bourse: boolean | null;
  est_active: boolean;
  statut_verification: StatutVerification;
  statut_verification_label: string;
  statut_editeur: 'active' | 'retiree' | null;
  image: string | null;
  a_examen_blanc: boolean;
  nb_examens_blancs: number;
  nb_modules: number;
  est_favori: boolean;
  dans_mon_parcours: boolean;
  statut_parcours: StatutParcours | null;
  updated_at: string;
}

export interface Ressource {
  id: number;
  certification: number;
  module: number | null;
  chapitre: number | null;
  titre: string;
  description: string | null;
  type_ressource: string;
  type_label: string;
  url: string | null;
  source: string | null;
  ordre: number;
}

export interface Chapitre {
  id: number;
  module: number;
  titre: string;
  description: string | null;
  contenu: string | null;
  contenu_points: string[];
  duree_estimee_minutes: number | null;
  competences: string[];
  ordre: number;
  ressources: Ressource[];
}

export interface ModuleFormation {
  id: number;
  certification: number;
  titre: string;
  description: string | null;
  objectifs: string[];
  duree_estimee_minutes: number | null;
  duree_totale_minutes: number | null;
  poids_examen: string | null;
  ordre: number;
  source: string;
  source_url: string | null;
  chapitres: Chapitre[];
  ressources: Ressource[];
}

export interface ExamBrief {
  id: number;
  titre: string;
  duree_minutes: number;
  note_reussite: number;
  nb_questions: number;
  est_publie: boolean;
}

export interface CertificationDetail extends CertificationSummary {
  libelle_tekup: string | null;
  categorie_tekup: string | null;
  niveau_officiel: string | null;
  description: string | null;
  objectifs: string[];
  public_cible: string | null;
  competences: string[];
  prerequis: string[];
  debouches: string[];
  technologies: string[];
  format_examen: string | null;
  nombre_questions: number | null;
  note_reussite: string | null;
  langue_examen: string | null;
  modalites_examen: string | null;
  prix_etudiant: string | null;
  source_url: string | null;
  guide_officiel_url: string | null;
  provider_url: string | null;
  source_catalogue: string | null;
  sources_complementaires: string[];
  note_source: string | null;
  date_consultation_source: string | null;
  provenance: Record<string, string>;
  programme: ModuleFormation[];
  ressources: Ressource[];
  examens_blancs: ExamBrief[];
  parcours_id: number | null;
  created_at: string;
}

export interface Option { value: string; label: string; count?: number }

export interface CatalogOptions {
  domaines: Option[];
  sous_domaines: Record<string, string[]>;
  niveaux: Option[];
  fournisseurs: string[];
  statuts_verification: Option[];
  types_ressource: Option[];
}

export interface Disponibilite {
  jour_semaine: number;
  jour_label?: string;
  duree_disponible_minutes: number;
}

export interface Progression {
  pourcentage: number | null;
  minutes_terminees: number;
  minutes_totales: number | null;
}

export interface Parcours {
  id: number;
  statut: StatutParcours;
  statut_label: string;
  date_debut: string;
  date_obtention: string | null;
  volume_horaire_estime: number | null;
  duree_seance_minutes: number | null;
  date_objectif: string | null;
  created_at: string;
  updated_at: string;
  certification: CertificationSummary;
  a_planning: boolean;
  disponibilites: Disponibilite[];
  progression: Progression;
}

export interface ApiErrorBody {
  detail?: string;
  code?: string;
  champs?: string[];
  [field: string]: unknown;
}

export interface CommencerResponse {
  parcours: Parcours;
  planning_id: number | null;
  planning_erreur: ApiErrorBody | null;
}

export interface Recommandation {
  id: number;
  rang: number;
  score: number;
  score_pourcentage: number;
  explication: string;
  details: {
    composantes: Record<string, number>;
    poids: Record<string, number>;
    raisons: { type: string; poids: number; texte: string }[];
    mots_cles: string[];
    competences_correspondantes: string[];
    niveau_utilise: string | null;
    niveau_estime: boolean;
    est_favori: boolean;
  };
  date_generation: string;
  version_modele: string;
  certification: CertificationSummary;
}

export interface RecommandationsResponse {
  statut: 'ok' | 'profil_incomplet' | 'aucun_resultat';
  profil_manquants: { champ: string; label: string }[];
  recalculees: boolean;
  methode: { version: string; poids: Record<string, number>; seuil: number; description: string };
  date_generation: string | null;
  results: Recommandation[];
}

export type StatutTache = 'a_faire' | 'en_cours' | 'terminee';

export interface Tache {
  id: number;
  titre: string;
  description: string | null;
  type_tache: 'etude' | 'revision' | 'examen_blanc';
  type_label: string;
  statut: StatutTache;
  statut_affiche: StatutTache | 'en_retard';
  statut_label: string;
  date_prevue: string;
  duree_estimee: number;
  date_realisation: string | null;
  ordre: number;
  module: number | null;
  module_titre: string | null;
  chapitre: number | null;
  chapitre_titre: string | null;
  certification: { id: number; code: string; nom: string; fournisseur: string; domaine: string };
  seance_id: number;
  parcours_id: number;
  examen_id: number | null;
  reportee_de: number | null;
}

export interface Seance {
  id: number;
  date: string;
  jour_semaine: number;
  titre: string;
  description: string | null;
  duree_estimee: number;
  ordre: number;
  minutes_terminees: number;
  taches: Tache[];
}

export interface Planning {
  id: number;
  version: number;
  statut: 'actif' | 'archive';
  motif: string;
  date_generation: string;
  date_debut: string;
  date_fin_estimee: string | null;
  volume_total_minutes: number;
  source_volume: 'programme' | 'certification' | 'etudiant';
  source_volume_label: string;
  parametres: Record<string, unknown>;
  avertissements: string[];
  certification: { id: number; code: string; nom: string; fournisseur: string; domaine: string; code_examen: string | null };
  statistiques: { taches: number; seances: number; a_faire: number; en_cours: number; terminee: number; en_retard: number; minutes_planifiees: number };
  seances: Seance[];
  parcours_certification: number;
}

export interface PlanningPayload {
  parcours_id: number;
  planning: Planning | null;
  historique_terminees: Tache[];
  progression: Progression;
  versions: { id: number; version: number; statut: string; motif: string; date_generation: string }[];
}

export interface PlanningSummary {
  parcours_id: number;
  certification: { id: number; code: string; nom: string; fournisseur: string; domaine: string };
  planning_id: number | null;
  version: number | null;
  date_fin_estimee: string | null;
  a_disponibilites: boolean;
  progression: Progression;
}

export interface DisponibilitesPayload {
  parcours_id: number;
  disponibilites: Disponibilite[];
  duree_seance_minutes: number | null;
  volume_horaire_estime: number | null;
  a_planning: boolean;
}

export interface CertRef { id: number; code: string; nom: string; fournisseur: string; domaine: string }

export interface ExamenEtudiant {
  id: number;
  titre: string;
  consignes: string | null;
  duree_minutes: number;
  note_reussite: number;
  nb_questions: number;
  certification: CertRef;
  statistiques: {
    nb_tentatives: number;
    meilleur_pourcentage: string | null;
    derniere_tentative: { id: number; statut: string; pourcentage: string; date_soumission: string } | null;
    tentative_en_cours: number | null;
    reussites: number;
  };
}

export interface QuestionEtudiant {
  id: number;
  texte: string;
  theme: string;
  position: number;
  type_reponse: 'unique' | 'multiple';
  nb_reponses_attendues: number;
  options: { id: number; texte: string; position: number }[];
}

export interface CorrectionQuestion {
  question_id: number | null;
  position: number;
  question: string;
  theme: string;
  explication: string | null;
  repondue: boolean;
  est_correcte: boolean;
  points_obtenus: number;
  options: { id: number; texte: string; est_correcte: boolean; selectionnee: boolean }[];
}

export interface Tentative {
  id: number;
  examen: { id: number; titre: string; certification: CertRef };
  date_debut: string;
  date_limite: string;
  date_soumission: string | null;
  score: number | null;
  score_max: number | null;
  pourcentage: string | null;
  note_reussite: number;
  statut: 'en_cours' | 'reussi' | 'non_reussi';
  statut_label: string;
  duree_effective_secondes: number | null;
  soumise_automatiquement: boolean;
  heure_serveur?: string;
  secondes_restantes?: number;
  questions?: QuestionEtudiant[];
  reponses?: Record<string, number[]>;
  consignes?: string | null;
  correction?: {
    bonnes_reponses: number;
    mauvaises_reponses: number;
    sans_reponse: number;
    par_theme: { theme: string; total: number; correctes: number }[];
    questions: CorrectionQuestion[];
  };
}

export interface DemandeExamen {
  id: number;
  reference: string;
  certification: CertRef & { code_examen: string | null; source_url: string | null };
  code_certification: string;
  date_demande: string;
  date_souhaitee: string | null;
  statut: 'soumise' | 'en_attente' | 'en_cours_traitement' | 'acceptee' | 'refusee';
  statut_label: string;
  informations_complementaires: string | null;
  commentaire_administration: string | null;
  date_mise_a_jour: string;
  historique: { id: number; ancien_statut: string | null; nouveau_statut: string; nouveau_statut_label: string; date: string; commentaire: string | null }[];
}

export interface Eligibilite {
  parcours_id: number;
  certification: CertRef & {
    code_examen: string | null;
    duree_examen_minutes: number | null;
    format_examen: string | null;
    langue_examen: string | null;
    modalites_examen: string | null;
    valeur_indicative: string | null;
    devise: string | null;
    incluse_frais_tekup: boolean | null;
    source_url: string | null;
  };
  meilleur_examen_blanc: { pourcentage: string; statut: string } | null;
}

export type IssueResultat = 'reussi' | 'non_reussi';
export type StatutResultat = 'en_attente' | 'valide' | 'refuse';

export interface ResultatDeclare {
  id: number;
  reference: string | null;
  certification: CertRef & { code_examen: string | null; source_url: string | null };
  demande: number | null;
  demande_reference: string | null;
  parcours: number | null;
  issue: IssueResultat;
  issue_label: string;
  score: string | null;
  date_examen: string;
  reference_attestation: string | null;
  justificatif_url: string | null;
  justificatif_nom: string | null;
  justificatif_taille: number | null;
  commentaire_etudiant: string | null;
  statut: StatutResultat;
  statut_label: string;
  commentaire_administration: string | null;
  date_declaration: string;
  date_validation: string | null;
  valide_par: number | null;
  valide_par_email: string | null;
  student_email?: string;
  student_name?: string;
}

export interface ResultatsResponse {
  statuts: { value: StatutResultat; label: string }[];
  issues: { value: IssueResultat; label: string }[];
  results: ResultatDeclare[];
}

export interface AdminResultatsResponse extends ResultatsResponse {
  count: number;
}

export interface EligibiliteResultat {
  parcours_id: number;
  certification: CertRef & { code_examen: string | null; note_reussite: string | null };
  demande_acceptee: { id: number; reference: string; date_souhaitee: string | null } | null;
}

export interface DecisionResultatPayload {
  statut: 'valide' | 'refuse';
  commentaire_administration?: string | null;
}

export interface Accueil {
  favoris: number;
  certifications_en_cours: number;
  certifications_obtenues: number;
  taches_terminees: number;
  taches_aujourdhui: number;
  taches_en_retard: number;
  tentatives_examen: number;
  demandes_ouvertes: number;
  recommandations: number;
  prochaine_seance: (Seance & { certification: { id: number; nom: string; code: string }; parcours_id: number }) | null;
}

// Dashboard (US19) & AI encouragement (US26)
export interface Encouragement {
  titre: string;
  message: string;
  source: 'llm' | 'fallback';
  source_label: string;
  date_generation: string;
  regenerated?: boolean;
}

export interface ActiviteRecente {
  type: string;
  icon: string;
  titre: string;
  description: string;
  date: string;
  link: string;
}

export interface DashboardCertifications {
  total: number;
  obtenues: number;
  en_cours: number;
  abandonnees: number;
  restantes: number;
  pourcentage_completion: number;
  repartition: { statut: StatutParcours; label: string; count: number; pourcentage: number }[];
  en_cours_details: { id: number; certification_id: number; code: string; nom: string; fournisseur: string; date_debut: string | null; date_objectif: string | null }[];
  obtenues_details: { id: number; certification_id: number; code: string; nom: string; fournisseur: string; date_obtention: string | null }[];
}

export interface DashboardExamens {
  tentatives_terminees: number;
  moyenne_pourcentage: number | null;
  meilleur_pourcentage: number | null;
  reussites: number;
  tentatives_en_cours: number;
  demandes_en_attente: number;
  note_reussite_examens: number[];
}

export interface Dashboard {
  student: { first_name: string; last_name: string; full_name: string };
  date: string;
  certifications: DashboardCertifications;
  examens: DashboardExamens;
  revision: { taches_terminees: number; taches_en_retard: number };
  activites_recentes: ActiviteRecente[];
  derniere_obtention: { certification: string; date: string } | null;
  dernier_examen: { titre: string; pourcentage: number | null; statut: string; date: string } | null;
  jours_depuis_activite: number | null;
  encouragement: Encouragement;
}

// Admin dashboard (US19)
export interface AdminStatItem {
  statut: string;
  label: string;
  count: number;
  pourcentage: number;
}

export interface AdminCertificationStat {
  id: number;
  code: string;
  nom: string;
  fournisseur: string;
  est_active: boolean;
  total_etudiants: number;
  obtenues: number;
  en_cours: number;
  abandonnees: number;
  taux_reussite: number;
}

export interface AdminStudentRow {
  id: number;
  nom: string;
  prenom: string;
  full_name: string;
  email: string;
  niveau_etude: string | null;
  filiere: string | null;
  actif: boolean;
  date_inscription: string;
  total_certifications: number;
  certifications_obtenues: number;
  certifications_en_cours: number;
  certifications_abandonnees: number;
  progression_pourcentage: number;
  examens_termines: number;
  examens_reussis: number;
  moyenne_examens: number | null;
  meilleur_examen: number | null;
  demande_examen_en_attente: boolean;
}

export interface AdminDashboard {
  generated_at: string;
  general: {
    total_students: number;
    active_students: number;
    total_certifications: number;
    active_certifications: number;
    inactive_certifications: number;
    total_certification_requests: number;
    total_exam_requests: number;
    completed_mock_exams: number;
    unread_admin_notifications: number;
  };
  certifications: {
    total: number;
    actives: number;
    inactives: number;
    status_distribution: AdminStatItem[];
    par_certification: AdminCertificationStat[];
    plus_populaires: AdminCertificationStat[];
    moins_populaires: AdminCertificationStat[];
    obtenues_vs_en_cours: AdminCertificationStat[];
    definition_taux_reussite: string;
  };
  examens: {
    tentatives_terminees: number;
    tentatives_en_cours: number;
    tentatives_reussies: number;
    tentatives_non_reussies: number;
    taux_reussite_tentatives: number;
    taux_echec_tentatives: number;
    etudiants_ayant_reussi_au_moins_un_examen: number;
    etudiants_n_ayant_jamais_reussi: number;
    etudiants_ayant_echoue_au_moins_un_examen: number;
    etudiants_ayant_echoue_sans_jamais_reussir: number;
    etudiants_avec_examen_termine: number;
    etudiants_sans_examen_termine: number;
    moyenne_pourcentage: number | null;
    meilleur_pourcentage: number | null;
    plus_bas_pourcentage: number | null;
    notes_reussite_configurees: number[];
    base_evaluation: string;
  };
  etudiants: {
    total_inscrits: number;
    actifs: number;
    avec_certification_obtenue: number;
    sans_certification_obtenue: number;
    en_cours_de_certification: number;
    avec_examen_termine: number;
    avec_demande_certification_en_attente: number;
    avec_demande_examen_en_attente: number;
    meilleures_progressions: AdminStudentRow[];
    performance_table: AdminStudentRow[];
  };
  demandes: {
    certifications: { total: number; en_attente: number; acceptee: number; refusee: number; distribution: AdminStatItem[] };
    examens: { total: number; en_attente: number; acceptee: number; refusee: number; distribution: AdminStatItem[] };
  };
  limitations: string[];
}

// Notifications (US24)
export type TypeNotification = 'demande_acceptee' | 'demande_refusee' | 'demande_statut'
  | 'commentaire_admin' | 'nouvelle_demande_examen' | 'nouveau_resultat'
  | 'resultat_valide' | 'resultat_refuse' | 'autre';

export interface Notification {
  id: number;
  audience: 'student' | 'admin';
  type: TypeNotification;
  type_label: string;
  titre: string;
  message: string;
  demande: number | null;
  demande_id: number | null;
  demande_reference: string | null;
  demande_statut: string | null;
  resultat: number | null;
  resultat_id: number | null;
  resultat_reference: string | null;
  resultat_statut: string | null;
  student_name: string | null;
  certification_nom: string | null;
  action_url: string | null;
  date_creation: string;
  lue: boolean;
  date_lecture: string | null;
}

export interface NotificationsResponse {
  count: number;
  unread_count: number;
  results: Notification[];
}

// Admin mock exams
export interface AdminOption { id?: number | null; texte: string; est_correcte: boolean; position?: number }
export interface AdminQuestion { id?: number | null; texte: string; theme: string; explication: string | null; position?: number; options: AdminOption[] }
export interface AdminExamSummary {
  id: number;
  certification: CertRef;
  titre: string;
  consignes: string | null;
  duree_minutes: number;
  note_reussite: number;
  est_publie: boolean;
  nb_questions: number;
  nb_tentatives: number;
  updated_at: string;
}
export interface AdminExamDetail extends AdminExamSummary { questions: AdminQuestion[]; created_at: string }
export interface AdminExamPayload {
  certification_id: number;
  titre: string;
  consignes: string | null;
  duree_minutes: number;
  note_reussite: number;
  est_publie: boolean;
  questions: AdminQuestion[];
}

/** Réponse de POST /certifications/:id/extraire-programme/ */
export interface ExtractionProgramme {
  status: string;
  confiance: 'officielle' | 'estimee';
  methode: 'llm' | 'heuristique' | 'competences';
  nb_modules: number;
  source_url: string | null;
  errors: string[];
}
// Espace d'échange (F25)
export interface MessageDiscussion {
  id: number;
  certification: number;
  contenu: string;
  citation: { id: number; nom: string; extrait: string } | null;
  auteur: { id: number; nom: string; role: Role; role_label: string };
  est_moi: boolean;
  date_publication: string;
}
export interface FilDiscussion { a_plus: boolean; results: MessageDiscussion[] }
export interface CanalDiscussion {
  certification: { id: number; nom: string; code: string; fournisseur: string; domaine: string };
  last_message: { id: number; contenu: string; auteur_nom: string; est_moi: boolean; date_publication: string } | null;
}
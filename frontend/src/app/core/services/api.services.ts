import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';
import { Observable, tap } from 'rxjs';

import { environment } from '../../../environments/environment';
import {
  Accueil,
  AdminExamDetail,
  AdminExamPayload,
  AdminExamSummary,
  CatalogOptions,
  CertificationDetail,
  CertificationSummary,
  Chapitre,
  CommencerResponse,
  AdminDashboard,
  Dashboard,
  DemandeExamen,
  Disponibilite,
  DisponibilitesPayload,
  Encouragement,
  ExtractionProgramme,
  Eligibilite,
  ExamenEtudiant,
  ModuleFormation,
  Paginated,
  Parcours,
  PlanningPayload,
  PlanningSummary,
  Progression,
  AdminResultatsResponse,
  DecisionResultatPayload,
  EligibiliteResultat,
  RecommandationsResponse,
  ResultatDeclare,
  ResultatsResponse,
  NotificationsResponse,
  Notification,
  Ressource,
  StatutTache,
  Tache,
  Tentative,
  FilDiscussion,
  MessageDiscussion,
  CanalDiscussion,
} from '../models/models';

const API = environment.apiUrl;

function params(filters: Record<string, string | number | boolean | null | undefined>): HttpParams {
  let p = new HttpParams();
  for (const [k, v] of Object.entries(filters)) {
    if (v !== null && v !== undefined && v !== '') p = p.set(k, String(v));
  }
  return p;
}

// --------------------------------------------------------------------- catalog
@Injectable({ providedIn: 'root' })
export class CatalogService {
  private http = inject(HttpClient);
  private options$?: Observable<CatalogOptions>;

  list(filters: Record<string, string | number | boolean | null | undefined>): Observable<Paginated<CertificationSummary>> {
    return this.http.get<Paginated<CertificationSummary>>(`${API}/certifications/`, { params: params(filters) });
  }
  detail(id: number): Observable<CertificationDetail> {
    return this.http.get<CertificationDetail>(`${API}/certifications/${id}/`);
  }
  options(): Observable<CatalogOptions> {
    return this.http.get<CatalogOptions>(`${API}/certifications/options/`);
  }
  create(payload: Partial<CertificationDetail>): Observable<CertificationDetail> {
    return this.http.post<CertificationDetail>(`${API}/certifications/`, payload);
  }
  update(id: number, payload: Partial<CertificationDetail>): Observable<CertificationDetail> {
    return this.http.patch<CertificationDetail>(`${API}/certifications/${id}/`, payload);
  }
  setActive(id: number, active: boolean): Observable<CertificationDetail> {
    return this.http.post<CertificationDetail>(`${API}/certifications/${id}/${active ? 'activer' : 'desactiver'}/`, {});
  }
  /** Admin : extrait modules + poids depuis le guide officiel dont le lien est renseigné. */
  extractProgramme(id: number, remplacer = false): Observable<ExtractionProgramme> {
    return this.http.post<ExtractionProgramme>(`${API}/certifications/${id}/extraire-programme/`, { remplacer });
  }
  // Programme (admin)
  createModule(payload: Partial<ModuleFormation>): Observable<ModuleFormation> {
    return this.http.post<ModuleFormation>(`${API}/admin/modules/`, payload);
  }
  updateModule(id: number, payload: Partial<ModuleFormation>): Observable<ModuleFormation> {
    return this.http.patch<ModuleFormation>(`${API}/admin/modules/${id}/`, payload);
  }
  deleteModule(id: number): Observable<void> {
    return this.http.delete<void>(`${API}/admin/modules/${id}/`);
  }
  reorderModules(certification: number, ordre: number[]): Observable<ModuleFormation[]> {
    return this.http.post<ModuleFormation[]>(`${API}/admin/modules/reordonner/`, { certification, ordre });
  }
  createChapter(payload: Partial<Chapitre>): Observable<Chapitre> {
    return this.http.post<Chapitre>(`${API}/admin/chapitres/`, payload);
  }
  updateChapter(id: number, payload: Partial<Chapitre>): Observable<Chapitre> {
    return this.http.patch<Chapitre>(`${API}/admin/chapitres/${id}/`, payload);
  }
  deleteChapter(id: number): Observable<void> {
    return this.http.delete<void>(`${API}/admin/chapitres/${id}/`);
  }
  reorderChapters(module: number, ordre: number[]): Observable<Chapitre[]> {
    return this.http.post<Chapitre[]>(`${API}/admin/chapitres/reordonner/`, { module, ordre });
  }
  createResource(payload: Partial<Ressource>): Observable<Ressource> {
    return this.http.post<Ressource>(`${API}/admin/ressources/`, payload);
  }
  updateResource(id: number, payload: Partial<Ressource>): Observable<Ressource> {
    return this.http.patch<Ressource>(`${API}/admin/ressources/${id}/`, payload);
  }
  deleteResource(id: number): Observable<void> {
    return this.http.delete<void>(`${API}/admin/ressources/${id}/`);
  }
}

// ------------------------------------------------------------------- favorites
@Injectable({ providedIn: 'root' })
export class FavoritesService {
  private http = inject(HttpClient);
  /** Shared count displayed in the sidebar, kept in sync on add/remove. */
  readonly count = signal<number | null>(null);
  /** Last change, so open pages can sync the heart state. */
  readonly changed = signal<{ id: number; fav: boolean } | null>(null);

  list(): Observable<{ count: number; results: { id: number; date_ajout: string; certification: CertificationSummary }[] }> {
    return this.http.get<{ count: number; results: { id: number; date_ajout: string; certification: CertificationSummary }[] }>(`${API}/me/favoris/`).pipe(
      tap((r) => this.count.set(r.count))
    );
  }
  add(id: number): Observable<unknown> {
    return this.http.post(`${API}/me/favoris/`, { certification_id: id }).pipe(tap(() => {
      this.count.update((c) => (c ?? 0) + 1);
      this.changed.set({ id, fav: true });
    }));
  }
  remove(id: number): Observable<void> {
    return this.http.delete<void>(`${API}/me/favoris/${id}/`).pipe(tap(() => {
      this.count.update((c) => Math.max(0, (c ?? 1) - 1));
      this.changed.set({ id, fav: false });
    }));
  }
}

// --------------------------------------------------------------------- journey
@Injectable({ providedIn: 'root' })
export class JourneyService {
  private http = inject(HttpClient);
  list(statut?: string): Observable<Parcours[]> {
    return this.http.get<Parcours[]>(`${API}/me/parcours/`, { params: params({ statut }) });
  }
  get(id: number): Observable<Parcours> {
    return this.http.get<Parcours>(`${API}/me/parcours/${id}/`);
  }
  commencer(payload: {
    certification_id: number; disponibilites: Disponibilite[]; date_debut?: string;
    duree_seance_minutes?: number | null; volume_horaire_estime?: number | null; date_objectif?: string | null;
  }): Observable<CommencerResponse> {
    return this.http.post<CommencerResponse>(`${API}/me/parcours/commencer/`, payload);
  }
  setStatut(id: number, statut: string): Observable<Parcours> {
    return this.http.patch<Parcours>(`${API}/me/parcours/${id}/`, { statut });
  }
  accueil(): Observable<Accueil> {
    return this.http.get<Accueil>(`${API}/me/accueil/`);
  }
}

// ------------------------------------------------------------- recommendations
@Injectable({ providedIn: 'root' })
export class RecommendationsService {
  private http = inject(HttpClient);
  get(): Observable<RecommandationsResponse> {
    return this.http.get<RecommandationsResponse>(`${API}/me/recommandations/`);
  }
  recompute(): Observable<RecommandationsResponse> {
    return this.http.post<RecommandationsResponse>(`${API}/me/recommandations/`, {});
  }
}

// -------------------------------------------------------------------- planning
@Injectable({ providedIn: 'root' })
export class PlanningService {
  private http = inject(HttpClient);
  summaries(): Observable<PlanningSummary[]> {
    return this.http.get<PlanningSummary[]>(`${API}/me/plannings/`);
  }
  planning(parcoursId: number): Observable<PlanningPayload> {
    return this.http.get<PlanningPayload>(`${API}/me/parcours/${parcoursId}/planning/`);
  }
  generate(parcoursId: number, confirmer: boolean, dateDebut?: string): Observable<PlanningPayload> {
    return this.http.post<PlanningPayload>(`${API}/me/parcours/${parcoursId}/planning/generer/`, { confirmer, date_debut: dateDebut });
  }
  adapt(parcoursId: number, confirmer: boolean): Observable<PlanningPayload> {
    return this.http.post<PlanningPayload>(`${API}/me/parcours/${parcoursId}/planning/adapter/`, { confirmer });
  }
  availability(parcoursId: number): Observable<DisponibilitesPayload> {
    return this.http.get<DisponibilitesPayload>(`${API}/me/parcours/${parcoursId}/disponibilites/`);
  }
  saveAvailability(parcoursId: number, body: { disponibilites: Disponibilite[]; duree_seance_minutes?: number | null; volume_horaire_estime?: number | null }): Observable<DisponibilitesPayload> {
    return this.http.put<DisponibilitesPayload>(`${API}/me/parcours/${parcoursId}/disponibilites/`, body);
  }
  tasks(filters: Record<string, string | number | undefined>): Observable<Tache[]> {
    return this.http.get<Tache[]>(`${API}/me/taches/`, { params: params(filters) });
  }
  history(): Observable<Tache[]> {
    return this.http.get<Tache[]>(`${API}/me/taches/historique/`);
  }
  setTask(id: number, statut: StatutTache): Observable<{ tache: Tache; progression: Progression }> {
    return this.http.patch<{ tache: Tache; progression: Progression }>(`${API}/me/taches/${id}/`, { statut });
  }
}

// ------------------------------------------------------------------ mock exams
@Injectable({ providedIn: 'root' })
export class ExamsService {
  private http = inject(HttpClient);
  list(): Observable<ExamenEtudiant[]> {
    return this.http.get<ExamenEtudiant[]>(`${API}/me/examens-blancs/`);
  }
  get(id: number): Observable<ExamenEtudiant> {
    return this.http.get<ExamenEtudiant>(`${API}/me/examens-blancs/${id}/`);
  }
  start(id: number): Observable<Tentative> {
    return this.http.post<Tentative>(`${API}/me/examens-blancs/${id}/tentatives/`, {});
  }
  attempt(id: number): Observable<Tentative> {
    return this.http.get<Tentative>(`${API}/me/tentatives/${id}/`);
  }
  attempts(examen?: number): Observable<Tentative[]> {
    return this.http.get<Tentative[]>(`${API}/me/tentatives/`, { params: params({ examen }) });
  }
  save(id: number, reponses: { question_id: number; option_ids: number[] }[]): Observable<unknown> {
    return this.http.put(`${API}/me/tentatives/${id}/reponses/`, { reponses });
  }
  submit(id: number, reponses: { question_id: number; option_ids: number[] }[]): Observable<Tentative> {
    return this.http.post<Tentative>(`${API}/me/tentatives/${id}/soumettre/`, { reponses });
  }
}

@Injectable({ providedIn: 'root' })
export class AdminExamsService {
  private http = inject(HttpClient);
  list(filters: Record<string, string | number | undefined> = {}): Observable<Paginated<AdminExamSummary>> {
    return this.http.get<Paginated<AdminExamSummary>>(`${API}/admin/examens-blancs/`, { params: params({ page_size: 100, ...filters }) });
  }
  get(id: number): Observable<AdminExamDetail> {
    return this.http.get<AdminExamDetail>(`${API}/admin/examens-blancs/${id}/`);
  }
  create(payload: AdminExamPayload): Observable<AdminExamDetail> {
    return this.http.post<AdminExamDetail>(`${API}/admin/examens-blancs/`, payload);
  }
  update(id: number, payload: AdminExamPayload): Observable<AdminExamDetail> {
    return this.http.put<AdminExamDetail>(`${API}/admin/examens-blancs/${id}/`, payload);
  }
  remove(id: number): Observable<void> {
    return this.http.delete<void>(`${API}/admin/examens-blancs/${id}/`);
  }
  publish(id: number, publish: boolean): Observable<AdminExamDetail> {
    return this.http.post<AdminExamDetail>(`${API}/admin/examens-blancs/${id}/${publish ? 'publier' : 'depublier'}/`, {});
  }
}

// --------------------------------------------------------------- exam requests
@Injectable({ providedIn: 'root' })
export class ExamRequestsService {
  private http = inject(HttpClient);
  list(statut?: string): Observable<{ statuts: { value: string; label: string }[]; results: DemandeExamen[] }> {
    return this.http.get<{ statuts: { value: string; label: string }[]; results: DemandeExamen[] }>(`${API}/me/demandes-examen/`, { params: params({ statut }) });
  }
  eligibility(): Observable<Eligibilite[]> {
    return this.http.get<Eligibilite[]>(`${API}/me/demandes-examen/eligibilite/`);
  }
  create(payload: { certification_id: number; date_souhaitee?: string | null; informations_complementaires?: string }): Observable<DemandeExamen> {
    return this.http.post<DemandeExamen>(`${API}/me/demandes-examen/`, payload);
  }
  adminList(statut?: string): Observable<{ statuts: { value: string; label: string }[]; count: number; results: DemandeExamen[] }> {
    return this.http.get<{ statuts: { value: string; label: string }[]; count: number; results: DemandeExamen[] }>(
      `${API}/admin/demandes-examen/`, { params: params({ statut }) });
  }
  adminDecision(id: number, payload: { statut: string; commentaire_administration?: string | null }): Observable<DemandeExamen> {
    return this.http.patch<DemandeExamen>(`${API}/admin/demandes-examen/${id}/`, payload);
  }
}

// ------------------------------------------------------------------- exam results
@Injectable({ providedIn: 'root' })
export class ResultsService {
  private http = inject(HttpClient);
  list(statut?: string): Observable<ResultatsResponse> {
    return this.http.get<ResultatsResponse>(`${API}/me/resultats/`, { params: params({ statut }) });
  }
  eligibility(): Observable<EligibiliteResultat[]> {
    return this.http.get<EligibiliteResultat[]>(`${API}/me/resultats/eligibilite/`);
  }
  create(payload: FormData): Observable<ResultatDeclare> {
    return this.http.post<ResultatDeclare>(`${API}/me/resultats/`, payload);
  }
  justificatif(admin: boolean, id: number, download = false): Observable<Blob> {
    const prefix = admin ? 'admin/resultats' : 'me/resultats';
    return this.http.get(`${API}/${prefix}/${id}/justificatif/`, {
      responseType: 'blob',
      params: download ? params({ download: '1' }) : undefined,
    });
  }
  adminList(filters: { statut?: string; issue?: string; q?: string } = {}): Observable<AdminResultatsResponse> {
    return this.http.get<AdminResultatsResponse>(`${API}/admin/resultats/`, {
      params: params(filters),
    });
  }
  adminDecision(id: number, payload: DecisionResultatPayload): Observable<ResultatDeclare> {
    return this.http.patch<ResultatDeclare>(`${API}/admin/resultats/${id}/valider/`, payload);
  }
}

// --------------------------------------------------------------------- dashboard
@Injectable({ providedIn: 'root' })
export class DashboardService {
  private http = inject(HttpClient);
  get(): Observable<Dashboard> {
    return this.http.get<Dashboard>(`${API}/me/tableau-de-bord/`);
  }
  admin(): Observable<AdminDashboard> {
    return this.http.get<AdminDashboard>(`${API}/admin/tableau-de-bord/`);
  }
  encouragement(): Observable<Encouragement> {
    return this.http.get<Encouragement>(`${API}/me/encouragement/`);
  }
  regenerateEncouragement(): Observable<Encouragement> {
    return this.http.post<Encouragement>(`${API}/me/encouragement/regenerer/`, {});
  }
}

// ------------------------------------------------------------------ notifications
@Injectable({ providedIn: 'root' })
export class NotificationsService {
  private http = inject(HttpClient);
  /** Unread count shared with the topbar bell and the notifications page. */
  readonly unreadCount = signal<number | null>(null);

  setUnreadCount(n: number): void { this.unreadCount.set(n); }
  adjustUnreadCount(delta: number): void {
    this.unreadCount.update((c) => c === null ? c : Math.max(0, c + delta));
  }

  list(filters: { lue?: boolean; type?: string } = {}): Observable<NotificationsResponse> {
    return this.http.get<NotificationsResponse>(`${API}/me/notifications/`, {
      params: params({ lue: filters.lue === undefined ? undefined : String(filters.lue).toLowerCase(),
                       type: filters.type }),
    }).pipe(tap((r) => this.unreadCount.set(r.unread_count)));
  }
  count(): Observable<{ count: number }> {
    return this.http.get<{ count: number }>(`${API}/me/notifications/non-lues/`).pipe(
      tap((r) => this.unreadCount.set(r.count)));
  }
  get(id: number): Observable<Notification> {
    return this.http.get<Notification>(`${API}/me/notifications/${id}/`);
  }
  markRead(id: number, lue = true): Observable<Notification> {
    return this.http.patch<Notification>(`${API}/me/notifications/${id}/`, { lue });
  }
  markAllRead(): Observable<{ modifiees: number; unread_count: number }> {
    return this.http.post<{ modifiees: number; unread_count: number }>(
      `${API}/me/notifications/marquer-toutes-lues/`, {}).pipe(
      tap((r) => this.unreadCount.set(r.unread_count)));
  }
  delete(id: number): Observable<void> {
    return this.http.delete<void>(`${API}/me/notifications/${id}/`);
  }
  deleteAll(): Observable<{ supprimees: number; unread_count: number }> {
    return this.http.delete<{ supprimees: number; unread_count: number }>(`${API}/me/notifications/tout-supprimer/`).pipe(
      tap((r) => this.unreadCount.set(r.unread_count)));
  }
}
// ------------------------------------------------------------------ discussion
@Injectable({ providedIn: 'root' })
export class DiscussionService {
  private http = inject(HttpClient);
  /** Brouillons non envoyés, conservés quand on change d'onglet (mémoire seulement). */
  readonly drafts = new Map<string, string>();

  messages(certificationId: number, avant?: number): Observable<FilDiscussion> {
    return this.http.get<FilDiscussion>(`${API}/certifications/${certificationId}/messages/`, { params: params({ avant }) });
  }
  publish(certificationId: number, contenu: string, reponseA: number | null = null): Observable<MessageDiscussion> {
    return this.http.post<MessageDiscussion>(`${API}/certifications/${certificationId}/messages/`, { contenu, reponse_a: reponseA });
  }
  channels(): Observable<{ results: CanalDiscussion[] }> {
    return this.http.get<{ results: CanalDiscussion[] }>(`${API}/me/discussions/`);
  }
}
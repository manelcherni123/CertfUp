import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { environment } from '../../environments/environment';
import {
  AdminExamRequest,
  ExamRequestItem,
  ExamRequestPayload,
  StatutDemande,
} from '../interfaces';

/** US15 / US16 — official certification exam requests. */
@Injectable({ providedIn: 'root' })
export class ExamRequestService {
  private base = `${environment.apiUrl}/me/demandes-examen/`;
  private adminBase = `${environment.apiUrl}/admin/demandes-examen/`;

  constructor(private http: HttpClient) {}

  list(): Observable<ExamRequestItem[]> {
    return this.http.get<ExamRequestItem[]>(this.base);
  }

  detail(id: number): Observable<ExamRequestItem> {
    return this.http.get<ExamRequestItem>(`${this.base}${id}/`);
  }

  create(payload: ExamRequestPayload): Observable<ExamRequestItem> {
    return this.http.post<ExamRequestItem>(this.base, payload);
  }

  adminList(statut?: StatutDemande): Observable<AdminExamRequest[]> {
    let params = new HttpParams();
    if (statut) params = params.set('statut', statut);
    return this.http.get<AdminExamRequest[]>(this.adminBase, { params });
  }

  adminUpdate(
    id: number,
    payload: { statut: StatutDemande; motif_decision?: string }
  ): Observable<AdminExamRequest> {
    return this.http.patch<AdminExamRequest>(`${this.adminBase}${id}/`, payload);
  }
}

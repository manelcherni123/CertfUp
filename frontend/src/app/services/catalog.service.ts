import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { environment } from '../../environments/environment';
import {
  CertificationDetail,
  CertificationPayload,
  CertificationSummary,
  Paginated,
} from '../interfaces';

export interface CertificationFilters {
  search?: string;
  domaine?: string;
  niveau?: string;
  est_actif?: boolean;
}

@Injectable({ providedIn: 'root' })
export class CatalogService {
  private base = `${environment.apiUrl}/certifications`;

  constructor(private http: HttpClient) {}

  list(
    filters: CertificationFilters = {},
    pageUrl?: string,
    pageSize?: number
  ): Observable<Paginated<CertificationSummary>> {
    if (pageUrl) {
      return this.http.get<Paginated<CertificationSummary>>(pageUrl);
    }
    let params = new HttpParams();
    if (filters.search) params = params.set('search', filters.search);
    if (filters.domaine) params = params.set('domaine', filters.domaine);
    if (filters.niveau) params = params.set('niveau', filters.niveau);
    if (filters.est_actif !== undefined) {
      params = params.set('est_actif', String(filters.est_actif));
    }
    if (pageSize) params = params.set('page_size', String(pageSize));
    return this.http.get<Paginated<CertificationSummary>>(this.base, { params });
  }

  listAllActive(): Observable<Paginated<CertificationSummary>> {
    return this.list({ est_actif: true }, undefined, 100);
  }

  detail(id: number): Observable<CertificationDetail> {
    return this.http.get<CertificationDetail>(`${this.base}/${id}/`);
  }

  create(payload: CertificationPayload): Observable<CertificationDetail> {
    return this.http.post<CertificationDetail>(this.base, payload);
  }

  update(id: number, payload: CertificationPayload): Observable<CertificationDetail> {
    return this.http.put<CertificationDetail>(`${this.base}/${id}/`, payload);
  }

  activer(id: number): Observable<CertificationDetail> {
    return this.http.post<CertificationDetail>(`${this.base}/${id}/activer/`, {});
  }

  desactiver(id: number): Observable<CertificationDetail> {
    return this.http.post<CertificationDetail>(`${this.base}/${id}/desactiver/`, {});
  }

  allForAdmin(): Observable<Paginated<CertificationSummary>> {
    return this.list({ est_actif: false });
  }
}
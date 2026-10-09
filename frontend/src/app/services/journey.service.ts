import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { environment } from '../../environments/environment';
import { JourneyItem, StatutParcours } from '../interfaces';

@Injectable({ providedIn: 'root' })
export class JourneyService {
  private base = `${environment.apiUrl}/me/parcours`;

  constructor(private http: HttpClient) {}

  list(): Observable<JourneyItem[]> {
    return this.http.get<JourneyItem[]>(this.base);
  }

  add(certificationId: number): Observable<JourneyItem> {
    return this.http.post<JourneyItem>(this.base, { certification_id: certificationId });
  }

  updateStatut(id: number, statut: StatutParcours): Observable<JourneyItem> {
    return this.http.patch<JourneyItem>(`${this.base}/${id}/`, { statut });
  }

  remove(id: number): Observable<void> {
    return this.http.delete<void>(`${this.base}/${id}/`);
  }
}
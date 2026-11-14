import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { environment } from '../../environments/environment';
import { RevisionTask } from '../interfaces';

/** US13 — revision task tracking for the connected student. */
@Injectable({ providedIn: 'root' })
export class RevisionService {
  private base = `${environment.apiUrl}/me/taches-revision/`;

  constructor(private http: HttpClient) {}

  list(): Observable<RevisionTask[]> {
    return this.http.get<RevisionTask[]>(this.base);
  }

  setCompleted(id: number, estTerminee: boolean): Observable<RevisionTask> {
    return this.http.patch<RevisionTask>(`${this.base}${id}/`, {
      est_terminee: estTerminee,
    });
  }
}

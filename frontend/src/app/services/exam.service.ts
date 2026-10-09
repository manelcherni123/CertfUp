import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { environment } from '../../environments/environment';
import { ExamPayload, MockExamDetail, MockExamSummary, Paginated } from '../interfaces';

@Injectable({ providedIn: 'root' })
export class ExamService {
  private base = `${environment.apiUrl}/admin/examens-blancs`;

  constructor(private http: HttpClient) {}

  list(pageUrl?: string): Observable<Paginated<MockExamSummary>> {
    return pageUrl
      ? this.http.get<Paginated<MockExamSummary>>(pageUrl)
      : this.http.get<Paginated<MockExamSummary>>(this.base);
  }

  detail(id: number): Observable<MockExamDetail> {
    return this.http.get<MockExamDetail>(`${this.base}/${id}/`);
  }

  create(payload: ExamPayload): Observable<MockExamDetail> {
    return this.http.post<MockExamDetail>(this.base, payload);
  }

  update(id: number, payload: ExamPayload): Observable<MockExamDetail> {
    return this.http.put<MockExamDetail>(`${this.base}/${id}/`, payload);
  }

  remove(id: number): Observable<void> {
    return this.http.delete<void>(`${this.base}/${id}/`);
  }
}
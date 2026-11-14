import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { environment } from '../../environments/environment';
import {
  ExamAttemptResult,
  ExamAttemptStart,
  ExamAttemptSummary,
  StudentMockExamDetail,
  StudentMockExamSummary,
  SubmitAnswer,
} from '../interfaces';

/**
 * US14 — student-facing mock exam workflow.
 *
 * Distinct from {@link ExamService}, which drives the administrator CRUD.
 * This service never receives correct answers before submission.
 */
@Injectable({ providedIn: 'root' })
export class MockExamService {
  private base = `${environment.apiUrl}/me`;

  constructor(private http: HttpClient) {}

  list(): Observable<StudentMockExamSummary[]> {
    return this.http.get<StudentMockExamSummary[]>(`${this.base}/examens-blancs/`);
  }

  detail(examId: number): Observable<StudentMockExamDetail> {
    return this.http.get<StudentMockExamDetail>(`${this.base}/examens-blancs/${examId}/`);
  }

  startAttempt(examId: number): Observable<ExamAttemptStart> {
    return this.http.post<ExamAttemptStart>(
      `${this.base}/examens-blancs/${examId}/tentatives/`,
      {}
    );
  }

  submit(attemptId: number, answers: SubmitAnswer[]): Observable<ExamAttemptResult> {
    return this.http.post<ExamAttemptResult>(
      `${this.base}/tentatives/${attemptId}/soumettre/`,
      { answers }
    );
  }

  attempt(attemptId: number): Observable<ExamAttemptResult> {
    return this.http.get<ExamAttemptResult>(`${this.base}/tentatives/${attemptId}/`);
  }

  myAttempts(): Observable<ExamAttemptSummary[]> {
    return this.http.get<ExamAttemptSummary[]>(`${this.base}/tentatives/`);
  }
}

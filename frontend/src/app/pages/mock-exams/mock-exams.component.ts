import { Component, OnInit, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';
import { finalize } from 'rxjs';

import { MockExamService } from '../../services/mock-exam.service';
import { ExamAttemptSummary, StudentMockExamSummary, firstErrorMessage } from '../../interfaces';

@Component({
  selector: 'app-mock-exams',
  imports: [RouterLink],
  styleUrl: './mock-exams.component.scss',
  templateUrl: './mock-exams.component.html',
})
export class MockExamsComponent implements OnInit {
  readonly exams = signal<StudentMockExamSummary[]>([]);
  readonly attempts = signal<ExamAttemptSummary[]>([]);
  readonly loading = signal(true);
  readonly error = signal('');

  constructor(private readonly mockExams: MockExamService) {}

  ngOnInit(): void {
    this.load();
  }

  load(): void {
    this.loading.set(true);
    this.error.set('');
    this.mockExams
      .list()
      .pipe(finalize(() => this.loading.set(false)))
      .subscribe({
        next: (exams) => this.exams.set(exams),
        error: (err: HttpErrorResponse) =>
          this.error.set(firstErrorMessage(err, 'Impossible de charger les examens blancs.')),
      });
    this.mockExams.myAttempts().subscribe({
      next: (attempts) => this.attempts.set(attempts),
      error: () => this.attempts.set([]),
    });
  }

  lastAttempt(examId: number): ExamAttemptSummary | undefined {
    return this.attempts().find((a) => a.exam.id === examId);
  }

  scoreBadge(reussi: boolean | null): string {
    if (reussi === null) return 'badge-gray';
    return reussi ? 'badge-success' : 'badge-danger';
  }
}

import { Component, OnInit, signal } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';
import { finalize } from 'rxjs';

import { MockExamService } from '../../services/mock-exam.service';
import { ExamAttemptResult, firstErrorMessage } from '../../interfaces';

@Component({
  selector: 'app-mock-exam-result',
  imports: [RouterLink],
  styleUrl: './mock-exam-result.component.scss',
  templateUrl: './mock-exam-result.component.html',
})
export class MockExamResultComponent implements OnInit {
  readonly result = signal<ExamAttemptResult | null>(null);
  readonly loading = signal(true);
  readonly error = signal('');

  constructor(
    private readonly route: ActivatedRoute,
    private readonly mockExams: MockExamService
  ) {}

  ngOnInit(): void {
    const attemptId = Number(this.route.snapshot.paramMap.get('attemptId'));
    this.mockExams
      .attempt(attemptId)
      .pipe(finalize(() => this.loading.set(false)))
      .subscribe({
        next: (result) => this.result.set(result),
        error: (err: HttpErrorResponse) =>
          this.error.set(firstErrorMessage(err, 'Résultat introuvable.')),
      });
  }
}

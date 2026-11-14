import { Component, OnInit, computed, signal } from '@angular/core';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';
import { finalize } from 'rxjs';

import { MockExamService } from '../../services/mock-exam.service';
import {
  ExamAttemptStart,
  StudentMockExamDetail,
  SubmitAnswer,
  firstErrorMessage,
} from '../../interfaces';

type Phase = 'intro' | 'taking';

@Component({
  selector: 'app-mock-exam-take',
  imports: [RouterLink],
  styleUrl: './mock-exam-take.component.scss',
  templateUrl: './mock-exam-take.component.html',
})
export class MockExamTakeComponent implements OnInit {
  readonly phase = signal<Phase>('intro');
  readonly exam = signal<StudentMockExamDetail | null>(null);
  readonly attempt = signal<ExamAttemptStart | null>(null);
  readonly answers = signal<Record<number, number>>({});
  readonly currentIndex = signal(0);

  readonly loading = signal(true);
  readonly starting = signal(false);
  readonly submitting = signal(false);
  readonly error = signal('');
  readonly showConfirm = signal(false);

  readonly questions = computed(() => this.exam()?.questions ?? []);
  readonly currentQuestion = computed(() => this.questions()[this.currentIndex()] ?? null);
  readonly answeredCount = computed(() => Object.keys(this.answers()).length);
  readonly totalQuestions = computed(() => this.questions().length);

  constructor(
    private readonly route: ActivatedRoute,
    private readonly router: Router,
    private readonly mockExams: MockExamService
  ) {}

  private get examId(): number {
    return Number(this.route.snapshot.paramMap.get('id'));
  }

  ngOnInit(): void {
    this.mockExams
      .detail(this.examId)
      .pipe(finalize(() => this.loading.set(false)))
      .subscribe({
        next: (exam) => this.exam.set(exam),
        error: (err: HttpErrorResponse) =>
          this.error.set(firstErrorMessage(err, 'Examen introuvable.')),
      });
  }

  start(): void {
    if (this.starting()) return;
    this.starting.set(true);
    this.error.set('');
    this.mockExams
      .startAttempt(this.examId)
      .pipe(finalize(() => this.starting.set(false)))
      .subscribe({
        next: (attempt) => {
          this.attempt.set(attempt);
          this.exam.set(attempt.exam);
          this.answers.set({});
          this.currentIndex.set(0);
          this.phase.set('taking');
        },
        error: (err: HttpErrorResponse) =>
          this.error.set(firstErrorMessage(err, "Impossible de démarrer l'examen.")),
      });
  }

  select(questionId: number, optionId: number): void {
    this.answers.update((map) => ({ ...map, [questionId]: optionId }));
  }

  isSelected(questionId: number, optionId: number): boolean {
    return this.answers()[questionId] === optionId;
  }

  goTo(index: number): void {
    if (index < 0 || index >= this.totalQuestions()) return;
    this.currentIndex.set(index);
  }

  prev(): void {
    this.goTo(this.currentIndex() - 1);
  }

  next(): void {
    this.goTo(this.currentIndex() + 1);
  }

  isAnswered(questionId: number): boolean {
    return this.answers()[questionId] !== undefined;
  }

  openConfirm(): void {
    this.showConfirm.set(true);
  }

  cancelConfirm(): void {
    this.showConfirm.set(false);
  }

  confirmSubmit(): void {
    const attempt = this.attempt();
    if (!attempt || this.submitting()) return;
    const payload: SubmitAnswer[] = this.questions().map((question) => ({
      question_id: question.id,
      option_id: this.answers()[question.id] ?? null,
    }));
    this.submitting.set(true);
    this.error.set('');
    this.mockExams
      .submit(attempt.id, payload)
      .pipe(finalize(() => this.submitting.set(false)))
      .subscribe({
        next: () => this.router.navigate(['/examens-blancs', this.examId, 'resultat', attempt.id]),
        error: (err: HttpErrorResponse) => {
          this.showConfirm.set(false);
          this.error.set(firstErrorMessage(err, "L'envoi de l'examen a échoué."));
        },
      });
  }
}

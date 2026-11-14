import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';
import { finalize } from 'rxjs';

import { ExamService } from '../../../services/exam.service';
import { CatalogService } from '../../../services/catalog.service';
import {
  CertificationSummary,
  ExamPayload,
  MockExamDetail,
  MockExamSummary,
  firstErrorMessage,
} from '../../../interfaces';

interface OptionDraft {
  texte: string;
  est_correcte: boolean;
}

interface QuestionDraft {
  texte: string;
  theme: string;
  explication: string;
  options: OptionDraft[];
}

interface ExamDraft {
  id: number | null;
  certification_id: number | null;
  titre: string;
  duree_minutes: number;
  note_reussite: number;
  questions: QuestionDraft[];
}

function emptyQuestion(): QuestionDraft {
  return {
    texte: '',
    theme: '',
    explication: '',
    options: [
      { texte: '', est_correcte: true },
      { texte: '', est_correcte: false },
      { texte: '', est_correcte: false },
      { texte: '', est_correcte: false },
    ],
  };
}

function emptyExam(): ExamDraft {
  return {
    id: null,
    certification_id: null,
    titre: '',
    duree_minutes: 45,
    note_reussite: 70,
    questions: [emptyQuestion()],
  };
}

@Component({
  selector: 'app-exams-admin',
  imports: [FormsModule],
  styleUrl: './exams-admin.component.scss',
  templateUrl: './exams-admin.component.html',
})
export class ExamsAdminComponent implements OnInit {
  readonly exams = signal<MockExamSummary[]>([]);
  readonly certifications = signal<CertificationSummary[]>([]);
  readonly loading = signal(true);
  readonly error = signal('');
  readonly message = signal('');

  readonly editorOpen = signal(false);
  readonly saving = signal(false);
  readonly formError = signal('');
  readonly draft = signal<ExamDraft>(emptyExam());

  protected readonly nextUrl = signal<string | null>(null);

  constructor(
    private readonly examService: ExamService,
    private readonly catalog: CatalogService
  ) {}

  ngOnInit(): void {
    this.examService
      .list()
      .pipe(finalize(() => this.loading.set(false)))
      .subscribe({
        next: (page) => {
          this.exams.set(page.results);
          this.nextUrl.set(page.next);
        },
        error: (err: HttpErrorResponse) => {
          this.error.set(firstErrorMessage(err, 'Impossible de charger les examens blancs.'));
        },
      });
    this.catalog
      .listAllActive()
      .pipe(finalize(() => {}))
      .subscribe({
        next: (page) => {
          this.certifications.set(page.results);
        },
        error: (err: HttpErrorResponse) => {
          this.message.set(firstErrorMessage(err, 'Impossible de charger la liste des certifications.'));
        },
      });
  }

  loadMore(): void {
    if (!this.nextUrl()) return;
    this.examService
      .list(this.nextUrl() as string)
      .pipe(finalize(() => {}))
      .subscribe({
        next: (page) => {
          this.exams.set([...this.exams(), ...page.results]);
          this.nextUrl.set(page.next);
        },
        error: (err: HttpErrorResponse) => {
          this.error.set(firstErrorMessage(err, 'Impossible de charger plus d’examens blancs.'));
        },
      });
  }

  openCreate(): void {
    this.draft.set(emptyExam());
    this.editorOpen.set(true);
    this.formError.set('');
  }

  openEdit(exam: MockExamSummary): void {
    this.formError.set('');
    this.examService
      .detail(exam.id)
      .pipe(finalize(() => {}))
      .subscribe({
        next: (detail: MockExamDetail) => {
          this.draft.set({
            id: detail.id,
            certification_id: detail.certification.id,
            titre: detail.titre,
            duree_minutes: detail.duree_minutes,
            note_reussite: detail.note_reussite,
            questions: detail.questions.map((q) => ({
              texte: q.texte,
              theme: q.theme,
              explication: q.explication ?? '',
              options: q.options.map((o) => ({ texte: o.texte, est_correcte: o.est_correcte })),
            })),
          });
          this.editorOpen.set(true);
        },
        error: (err: HttpErrorResponse) => {
          this.message.set(firstErrorMessage(err, 'Impossible de charger cet examen.'));
        },
      });
  }

  closeEditor(): void {
    this.editorOpen.set(false);
  }

  addQuestion(): void {
    this.draft.update((d) => ({ ...d, questions: [...d.questions, emptyQuestion()] }));
  }

  removeQuestion(index: number): void {
    this.draft.update((d) => ({
      ...d,
      questions: d.questions.filter((_, i) => i !== index),
    }));
  }

  addOption(question: QuestionDraft): void {
    if (question.options.length >= 6) return;
    question.options = [...question.options, { texte: '', est_correcte: false }];
    this.draft.set({ ...this.draft() });
  }

  removeOption(question: QuestionDraft, index: number): void {
    if (question.options.length <= 2) return;
    const removed = question.options.splice(index, 1)[0];
    if (removed.est_correcte) {
      question.options[0].est_correcte = true;
    }
    this.draft.set({ ...this.draft() });
  }

  setCorrect(question: QuestionDraft, index: number): void {
    question.options = question.options.map((o, i) => ({ ...o, est_correcte: i === index }));
    this.draft.set({ ...this.draft() });
  }

  submit(): void {
    const d = this.draft();
    if (!d.certification_id) {
      this.formError.set('Sélectionnez une certification.');
      return;
    }
    if (!d.titre.trim()) {
      this.formError.set('Le titre est obligatoire.');
      return;
    }
    if (!d.questions.length) {
      this.formError.set('Ajoutez au moins une question.');
      return;
    }

    const clean = (s: string): string => s.trim();
    const questions = [];
    for (const q of d.questions) {
      if (!q.texte.trim()) {
        this.formError.set('Chaque question doit avoir un texte.');
        return;
      }
      if (q.options.length < 2 || q.options.length > 6) {
        this.formError.set('Chaque question doit comporter entre 2 et 6 options.');
        return;
      }
      const options = q.options.map((o) => ({
        texte: clean(o.texte),
        est_correcte: o.est_correcte,
      }));
      if (options.some((o) => !o.texte)) {
        this.formError.set('Chaque option doit avoir un texte.');
        return;
      }
      if (!options.some((o) => o.est_correcte)) {
        this.formError.set('Chaque question doit avoir au moins une bonne réponse.');
        return;
      }
      questions.push({
        texte: clean(q.texte),
        theme: clean(q.theme) || 'Général',
        explication: clean(q.explication),
        options,
      });
    }

    const payload: ExamPayload = {
      certification_id: d.certification_id,
      titre: clean(d.titre),
      duree_minutes: d.duree_minutes,
      note_reussite: d.note_reussite,
      questions,
    };

    this.saving.set(true);
    this.formError.set('');
    const request = d.id
      ? this.examService.update(d.id, payload)
      : this.examService.create(payload);
    request
      .pipe(finalize(() => this.saving.set(false)))
      .subscribe({
        next: () => {
          this.editorOpen.set(false);
          this.message.set(
            d.id
              ? 'Examen blanc mis à jour avec succès.'
              : 'Examen blanc créé avec succès.'
          );
          this.reloadExams();
        },
        error: (err: HttpErrorResponse) => {
          this.formError.set(firstErrorMessage(err, 'Enregistrement impossible.'));
        },
      });
  }

  private reloadExams(): void {
    this.examService
      .list()
      .pipe(finalize(() => {}))
      .subscribe({
        next: (page) => {
          this.exams.set(page.results);
          this.nextUrl.set(page.next);
        },
        error: (err: HttpErrorResponse) => {
          this.error.set(firstErrorMessage(err, 'Impossible de recharger les examens blancs.'));
        },
      });
  }

  remove(exam: MockExamSummary): void {
    if (!confirm(`Supprimer l'examen blanc « ${exam.titre} » ?`)) return;
    this.message.set('');
    this.examService
      .remove(exam.id)
      .pipe(finalize(() => {}))
      .subscribe({
        next: () => {
          this.exams.update((list) => list.filter((e) => e.id !== exam.id));
          this.message.set('Examen blanc supprimé.');
        },
        error: (err: HttpErrorResponse) => {
          this.message.set(firstErrorMessage(err, 'Suppression impossible.'));
        },
      });
  }
}
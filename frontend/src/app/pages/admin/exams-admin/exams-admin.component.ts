import { Component, OnInit } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';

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
  exams: MockExamSummary[] = [];
  certifications: CertificationSummary[] = [];
  loading = true;
  error = '';
  message = '';

  editorOpen = false;
  saving = false;
  formError = '';
  draft: ExamDraft = emptyExam();

  protected nextUrl: string | null = null;

  constructor(
    private readonly examService: ExamService,
    private readonly catalog: CatalogService
  ) {}

  ngOnInit(): void {
    this.examService.list().subscribe({
      next: (page) => {
        this.exams = page.results;
        this.nextUrl = page.next;
        this.loading = false;
      },
      error: (err: HttpErrorResponse) => {
        this.loading = false;
        this.error = firstErrorMessage(err, 'Impossible de charger les examens blancs.');
      },
    });
    this.catalog.listAllActive().subscribe({
      next: (page) => {
        this.certifications = page.results;
      },
      error: () => undefined,
    });
  }

  loadMore(): void {
    if (!this.nextUrl) return;
    this.examService.list(this.nextUrl).subscribe({
      next: (page) => {
        this.exams = [...this.exams, ...page.results];
        this.nextUrl = page.next;
      },
      error: () => undefined,
    });
  }

  openCreate(): void {
    this.draft = emptyExam();
    this.editorOpen = true;
    this.formError = '';
  }

  openEdit(exam: MockExamSummary): void {
    this.formError = '';
    this.examService.detail(exam.id).subscribe({
      next: (detail) => {
        this.draft = {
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
        };
        this.editorOpen = true;
      },
      error: (err: HttpErrorResponse) => {
        this.message = firstErrorMessage(err, 'Impossible de charger cet examen.');
      },
    });
  }

  closeEditor(): void {
    this.editorOpen = false;
  }

  addQuestion(): void {
    this.draft.questions.push(emptyQuestion());
  }

  removeQuestion(index: number): void {
    this.draft.questions.splice(index, 1);
  }

  addOption(question: QuestionDraft): void {
    if (question.options.length >= 6) return;
    question.options.push({ texte: '', est_correcte: false });
  }

  removeOption(question: QuestionDraft, index: number): void {
    if (question.options.length <= 2) return;
    const removed = question.options.splice(index, 1)[0];
    if (removed.est_correcte) {
      question.options[0].est_correcte = true;
    }
  }

  setCorrect(question: QuestionDraft, index: number): void {
    for (const option of question.options) {
      option.est_correcte = false;
    }
    question.options[index].est_correcte = true;
  }

  submit(): void {
    const d = this.draft;
    if (!d.certification_id) {
      this.formError = 'Sélectionnez une certification.';
      return;
    }
    if (!d.titre.trim()) {
      this.formError = 'Le titre est obligatoire.';
      return;
    }
    if (!d.questions.length) {
      this.formError = 'Ajoutez au moins une question.';
      return;
    }

    const clean = (s: string): string => s.trim();
    const questions = [];
    for (const q of d.questions) {
      if (!q.texte.trim()) {
        this.formError = 'Chaque question doit avoir un texte.';
        return;
      }
      if (q.options.length < 2 || q.options.length > 6) {
        this.formError = 'Chaque question doit comporter entre 2 et 6 options.';
        return;
      }
      const options = q.options.map((o) => ({
        texte: clean(o.texte),
        est_correcte: o.est_correcte,
      }));
      if (options.some((o) => !o.texte)) {
        this.formError = 'Chaque option doit avoir un texte.';
        return;
      }
      if (!options.some((o) => o.est_correcte)) {
        this.formError = 'Chaque question doit avoir au moins une bonne réponse.';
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

    this.saving = true;
    this.formError = '';
    const request = d.id
      ? this.examService.update(d.id, payload)
      : this.examService.create(payload);
    request.subscribe({
      next: () => {
        this.saving = false;
        this.editorOpen = false;
        this.message = d.id
          ? 'Examen blanc mis à jour avec succès.'
          : 'Examen blanc créé avec succès.';
        this.examService.list().subscribe((page) => {
          this.exams = page.results;
          this.nextUrl = page.next;
        });
      },
      error: (err: HttpErrorResponse) => {
        this.saving = false;
        this.formError = firstErrorMessage(err, 'Enregistrement impossible.');
      },
    });
  }

  remove(exam: MockExamSummary): void {
    if (!confirm(`Supprimer l'examen blanc « ${exam.titre} » ?`)) return;
    this.examService.remove(exam.id).subscribe({
      next: () => {
        this.exams = this.exams.filter((e) => e.id !== exam.id);
        this.message = 'Examen blanc supprimé.';
      },
      error: (err: HttpErrorResponse) => {
        this.message = firstErrorMessage(err, 'Suppression impossible.');
      },
    });
  }
}
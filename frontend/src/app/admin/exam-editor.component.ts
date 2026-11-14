import { ChangeDetectionStrategy, Component, inject, input, signal } from '@angular/core';
import { AbstractControl, FormArray, FormBuilder, FormGroup, ReactiveFormsModule, ValidationErrors, Validators } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatCheckboxModule } from '@angular/material/checkbox';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatSlideToggleModule } from '@angular/material/slide-toggle';
import { MatTooltipModule } from '@angular/material/tooltip';
import { Router, RouterLink } from '@angular/router';

import { AdminExamDetail, AdminExamPayload, AdminQuestion, CertificationSummary } from '../core/models/models';
import { AdminExamsService, CatalogService } from '../core/services/api.services';
import { DialogService } from '../core/services/dialog.service';
import { ToastService } from '../core/services/toast.service';
import { apiError } from '../core/utils/format';

function optionsRule(ctrl: AbstractControl): ValidationErrors | null {
  const arr = ctrl as FormArray;
  if (arr.length < 2 || arr.length > 6) return { count: true };
  return arr.controls.some((c) => c.get('est_correcte')?.value) ? null : { noCorrect: true };
}

type OptionForm = FormGroup<{ id: import('@angular/forms').FormControl<number | null>; texte: import('@angular/forms').FormControl<string>; est_correcte: import('@angular/forms').FormControl<boolean> }>;

/** US07 — création / modification d'un examen blanc (FormArray questions → options). */
@Component({
  selector: 'app-exam-editor',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [ReactiveFormsModule, RouterLink, MatButtonModule, MatCheckboxModule, MatFormFieldModule, MatInputModule, MatSelectModule, MatSlideToggleModule, MatTooltipModule],
  templateUrl: './exam-editor.component.html',
  styleUrl: './exam-editor.component.scss',
})
export class ExamEditorComponent {
  private fb = inject(FormBuilder).nonNullable;
  private service = inject(AdminExamsService);
  private catalog = inject(CatalogService);
  private dialog = inject(DialogService);
  private toast = inject(ToastService);
  private router = inject(Router);
  readonly id = input<string>();

  readonly certifications = signal<CertificationSummary[]>([]);
  readonly loading = signal(true);
  readonly saving = signal(false);
  readonly error = signal('');
  readonly attempts = signal(0);
  readonly letters = 'ABCDEF';

  readonly form = this.fb.group({
    certification_id: [null as number | null, Validators.required],
    titre: ['', [Validators.required, Validators.maxLength(200)]],
    consignes: [''],
    duree_minutes: [30, [Validators.required, Validators.min(1), Validators.max(300)]],
    note_reussite: [70, [Validators.required, Validators.min(0), Validators.max(100)]],
    est_publie: [true],
    questions: this.fb.array<FormGroup>([], Validators.minLength(1)),
  });

  get questions(): FormArray<FormGroup> { return this.form.controls.questions; }
  options(q: AbstractControl): FormArray<OptionForm> { return q.get('options') as FormArray<OptionForm>; }

  ngOnInit(): void {
    this.catalog.list({ statut: 'actif', page_size: 100, ordering: 'nom' }).subscribe({
      next: (r) => {
        this.certifications.set(r.results);
        if (r.next) this.catalog.list({ statut: 'actif', page_size: 100, page: 2, ordering: 'nom' }).subscribe((r2) => this.certifications.update((l) => [...l, ...r2.results]));
      },
    });
    const id = this.id();
    if (id) {
      this.service.get(Number(id)).subscribe({
        next: (e) => { this.fill(e); this.loading.set(false); },
        error: (e) => { this.error.set(apiError(e)); this.loading.set(false); },
      });
    } else {
      this.addQuestion();
      this.loading.set(false);
    }
  }

  private fill(e: AdminExamDetail): void {
    this.attempts.set(e.nb_tentatives);
    this.form.patchValue({ certification_id: e.certification.id, titre: e.titre, consignes: e.consignes ?? '', duree_minutes: e.duree_minutes,
      note_reussite: e.note_reussite, est_publie: e.est_publie });
    this.questions.clear();
    for (const q of e.questions) this.questions.push(this.questionGroup(q));
    this.form.markAsPristine();
  }

  private optionGroup(o?: { id?: number | null; texte: string; est_correcte: boolean }): OptionForm {
    return this.fb.group({ id: [o?.id ?? null as number | null], texte: [o?.texte ?? '', [Validators.required, Validators.maxLength(500)]], est_correcte: [o?.est_correcte ?? false] }) as unknown as OptionForm;
  }

  private questionGroup(q?: AdminQuestion): FormGroup {
    const opts = (q?.options ?? [{ texte: '', est_correcte: true }, { texte: '', est_correcte: false }]).map((o) => this.optionGroup(o));
    return this.fb.group({
      id: [q?.id ?? null as number | null],
      texte: [q?.texte ?? '', Validators.required],
      theme: [q?.theme ?? '', [Validators.required, Validators.maxLength(100)]],
      explication: [q?.explication ?? ''],
      options: this.fb.array(opts, optionsRule),
    });
  }

  addQuestion(): void {
    this.questions.push(this.questionGroup());
    setTimeout(() => document.getElementById(`q-${this.questions.length - 1}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' }));
  }
  duplicate(i: number): void {
    const v = this.questions.at(i).getRawValue() as AdminQuestion;
    this.questions.insert(i + 1, this.questionGroup({ ...v, id: null, options: v.options.map((o) => ({ ...o, id: null })) }));
  }
  removeQuestion(i: number): void {
    if (this.questions.length === 1) { this.toast.warning('Un examen doit contenir au moins une question.'); return; }
    this.dialog.confirm({ title: 'Supprimer cette question ?', message: `La question ${i + 1} et ses options seront retirées à l'enregistrement.`,
      icon: 'delete', tone: 'danger', confirmLabel: 'Retirer' }).subscribe((ok) => { if (ok) { this.questions.removeAt(i); this.form.markAsDirty(); } });
  }
  move(i: number, d: number): void {
    const ctrl = this.questions.at(i);
    this.questions.removeAt(i);
    this.questions.insert(i + d, ctrl);
    this.form.markAsDirty();
  }
  addOption(q: AbstractControl): void {
    const arr = this.options(q);
    if (arr.length >= 6) return;
    arr.push(this.optionGroup());
  }
  removeOption(q: AbstractControl, j: number): void {
    const arr = this.options(q);
    if (arr.length <= 2) return;
    arr.removeAt(j);
    arr.markAsDirty();
  }

  save(): void {
    this.error.set('');
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      const bad = this.questions.controls.findIndex((q) => q.invalid);
      this.error.set(bad >= 0 ? `La question ${bad + 1} est incomplète : texte, thème, 2 à 6 options et au moins une bonne réponse.` : 'Complétez les informations générales.');
      if (bad >= 0) document.getElementById(`q-${bad}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' });
      return;
    }
    const v = this.form.getRawValue();
    const payload: AdminExamPayload = {
      certification_id: v.certification_id!, titre: v.titre.trim(), consignes: v.consignes.trim() || null, duree_minutes: v.duree_minutes,
      note_reussite: v.note_reussite, est_publie: v.est_publie,
      questions: (v.questions as AdminQuestion[]).map((q) => ({
        id: q.id, texte: q.texte.trim(), theme: q.theme.trim(), explication: (q.explication ?? '').trim() || null,
        options: q.options.map((o) => ({ id: o.id, texte: o.texte.trim(), est_correcte: o.est_correcte })),
      })),
    };
    const go = () => {
      this.saving.set(true);
      const call = this.id() ? this.service.update(Number(this.id()), payload) : this.service.create(payload);
      call.subscribe({
        next: (e) => { this.saving.set(false); this.toast.success(this.id() ? 'Examen blanc enregistré.' : 'Examen blanc créé.'); this.form.markAsPristine();
          if (!this.id()) this.router.navigate(['/admin/examens-blancs', e.id]); else this.fill(e); },
        error: (e) => { this.saving.set(false); this.error.set(apiError(e)); },
      });
    };
    if (this.attempts()) {
      this.dialog.confirm({ title: 'Enregistrer les modifications ?', message: `${this.attempts()} tentative(s) existent déjà pour cet examen.`,
        details: ['Les corrections déjà rendues aux étudiants restent inchangées (instantané conservé).', 'Les prochaines tentatives utiliseront la nouvelle version.'],
        icon: 'save', tone: 'warning', confirmLabel: 'Enregistrer' }).subscribe((ok) => { if (ok) go(); });
    } else go();
  }

  cancel(): void {
    if (!this.form.dirty) { this.router.navigate(['/admin/examens-blancs']); return; }
    this.dialog.confirm({ title: 'Quitter sans enregistrer ?', message: 'Les modifications en cours seront perdues.', icon: 'undo', tone: 'warning',
      confirmLabel: 'Quitter', cancelLabel: 'Rester' }).subscribe((ok) => { if (ok) this.router.navigate(['/admin/examens-blancs']); });
  }
}

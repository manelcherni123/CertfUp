import { ChangeDetectionStrategy, Component, DestroyRef, computed, inject, input, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatButtonToggleModule } from '@angular/material/button-toggle';
import { MatTooltipModule } from '@angular/material/tooltip';
import { RouterLink } from '@angular/router';

import { Tentative } from '../core/models/models';
import { ExamsService } from '../core/services/api.services';
import { DialogService } from '../core/services/dialog.service';
import { ToastService } from '../core/services/toast.service';
import { apiError } from '../core/utils/format';
import { EmptyStateComponent } from '../shared/components/empty-state.component';
import { IllustrationComponent } from '../shared/components/illustration.component';
import { PctPipe } from '../shared/pipes/format.pipes';

@Component({
  selector: 'app-exam-attempt',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterLink, MatButtonModule, MatButtonToggleModule, MatTooltipModule, EmptyStateComponent, IllustrationComponent, PctPipe],
  templateUrl: './exam-attempt.component.html',
  styleUrl: './exam-attempt.component.scss',
})
export class ExamAttemptComponent {
  private service = inject(ExamsService);
  private dialog = inject(DialogService);
  private toast = inject(ToastService);
  readonly id = input.required<string>();

  readonly attempt = signal<Tentative | null>(null);
  readonly loading = signal(true);
  readonly error = signal('');
  readonly index = signal(0);
  readonly answers = signal<Record<number, number[]>>({});
  readonly remaining = signal(0);
  readonly submitting = signal(false);
  readonly saveState = signal<'idle' | 'saving' | 'saved' | 'error'>('idle');
  readonly filter = signal<'toutes' | 'erreurs'>('toutes');
  private dirty = new Set<number>();
  private timer?: ReturnType<typeof setInterval>;
  private deadline = 0;

  readonly questions = computed(() => this.attempt()?.questions ?? []);
  readonly question = computed(() => this.questions()[this.index()] ?? null);
  readonly answeredCount = computed(() => this.questions().filter((q) => (this.answers()[q.id] ?? []).length).length);
  readonly progress = computed(() => (this.questions().length ? (this.answeredCount() / this.questions().length) * 100 : 0));
  readonly clock = computed(() => {
    const s = Math.max(0, this.remaining());
    return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
  });
  readonly urgent = computed(() => this.remaining() <= 60);
  readonly correction = computed(() => this.attempt()?.correction ?? null);
  readonly shownCorrections = computed(() => (this.correction()?.questions ?? []).filter((q) => this.filter() === 'toutes' || !q.est_correcte));

  constructor() {
    inject(DestroyRef).onDestroy(() => { if (this.timer) clearInterval(this.timer); this.flush(); });
  }

  ngOnInit(): void { this.load(); }

  load(): void {
    this.loading.set(true);
    this.service.attempt(Number(this.id())).subscribe({
      next: (a) => this.setAttempt(a),
      error: (e) => { this.error.set(apiError(e)); this.loading.set(false); },
    });
  }

  private setAttempt(a: Tentative): void {
    this.attempt.set(a);
    this.loading.set(false);
    if (a.statut === 'en_cours') {
      const restored: Record<number, number[]> = {};
      for (const [k, v] of Object.entries(a.reponses ?? {})) restored[+k] = v;
      this.answers.set(restored);
      this.deadline = Date.now() + (a.secondes_restantes ?? 0) * 1000;
      this.tick();
      if (this.timer) clearInterval(this.timer);
      this.timer = setInterval(() => this.tick(), 1000);
    } else if (this.timer) {
      clearInterval(this.timer);
    }
  }

  private tick(): void {
    const left = Math.round((this.deadline - Date.now()) / 1000);
    this.remaining.set(left);
    if (left <= 0 && this.attempt()?.statut === 'en_cours' && !this.submitting()) {
      if (this.timer) clearInterval(this.timer);
      this.toast.warning('Temps écoulé : vos réponses sont envoyées pour correction.');
      this.submit();
    }
  }

  isSelected(qid: number, oid: number): boolean { return (this.answers()[qid] ?? []).includes(oid); }

  choose(qid: number, oid: number, multiple: boolean): void {
    this.answers.update((all) => {
      const current = all[qid] ?? [];
      const next = multiple ? (current.includes(oid) ? current.filter((x) => x !== oid) : [...current, oid]) : [oid];
      return { ...all, [qid]: next };
    });
    this.dirty.add(qid);
  }

  go(i: number): void {
    if (i < 0 || i >= this.questions().length) return;
    this.flush();
    this.index.set(i);
  }

  /** Saves changed answers so nothing is lost while navigating. */
  private flush(): void {
    const a = this.attempt();
    if (!a || a.statut !== 'en_cours' || !this.dirty.size) return;
    const payload = [...this.dirty].map((qid) => ({ question_id: qid, option_ids: this.answers()[qid] ?? [] }));
    this.dirty.clear();
    this.saveState.set('saving');
    this.service.save(a.id, payload).subscribe({
      next: () => this.saveState.set('saved'),
      error: () => { this.saveState.set('error'); payload.forEach((p) => this.dirty.add(p.question_id)); },
    });
  }

  finish(): void {
    const missing = this.questions().length - this.answeredCount();
    this.dialog.confirm({
      title: "Terminer l'examen ?",
      message: missing ? `${missing} question(s) sans réponse seront comptées comme fausses.` : 'Toutes les questions ont une réponse.',
      icon: 'assignment_turned_in', tone: missing ? 'warning' : 'royal', confirmLabel: 'Soumettre mes réponses', cancelLabel: "Continuer l'examen",
    }).subscribe((ok) => { if (ok) this.submit(); });
  }

  private submit(): void {
    const a = this.attempt();
    if (!a) return;
    this.submitting.set(true);
    const reponses = Object.entries(this.answers()).map(([k, v]) => ({ question_id: +k, option_ids: v }));
    this.dirty.clear();
    this.service.submit(a.id, reponses).subscribe({
      next: (res) => {
        this.submitting.set(false);
        this.setAttempt(res);
        window.scrollTo({ top: 0, behavior: 'smooth' });
        this.toast[res.statut === 'reussi' ? 'success' : 'info'](res.statut === 'reussi' ? 'Examen blanc réussi !' : 'Correction disponible.');
      },
      error: (e) => { this.submitting.set(false); this.toast.error(apiError(e, 'La soumission a échoué. Réessayez : vos réponses sont conservées.')); },
    });
  }

  duration(s: number | null): string {
    if (s === null) return '—';
    const m = Math.floor(s / 60);
    return `${m} min ${String(s % 60).padStart(2, '0')} s`;
  }
  pct(a: number, b: number): number { return b ? Math.round((a / b) * 100) : 0; }
}

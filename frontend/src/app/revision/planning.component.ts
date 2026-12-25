import { NgTemplateOutlet } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, inject, input, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatButtonToggleModule } from '@angular/material/button-toggle';
import { MatExpansionModule } from '@angular/material/expansion';
import { MatTooltipModule } from '@angular/material/tooltip';
import { Router, RouterLink } from '@angular/router';

import { ApiErrorBody, PlanningPayload, PlanningSummary, Progression, Seance, Tache } from '../core/models/models';
import { PlanningService } from '../core/services/api.services';
import { DialogService } from '../core/services/dialog.service';
import { ToastService } from '../core/services/toast.service';
import { JOURS, JOURS_COURTS, apiError, isoDate } from '../core/utils/format';
import { CertVisualComponent } from '../shared/components/cert-visual.component';
import { EmptyStateComponent } from '../shared/components/empty-state.component';
import { ProgressRingComponent } from '../shared/components/progress-ring.component';
import { FrDatePipe, MinutesPipe } from '../shared/pipes/format.pipes';
import { AvailabilityDialogComponent } from './availability-dialog.component';
import { TaskDialogComponent } from './task-dialog.component';

interface DayColumn { date: string; label: string; dayNum: number; isToday: boolean; seances: Seance[] }

@Component({
  selector: 'app-planning',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [NgTemplateOutlet, RouterLink, MatButtonModule, MatButtonToggleModule, MatExpansionModule, MatTooltipModule, CertVisualComponent, EmptyStateComponent,
    ProgressRingComponent, FrDatePipe, MinutesPipe],
  templateUrl: './planning.component.html',
  styleUrl: './planning.component.scss',
})
export class PlanningComponent {
  private service = inject(PlanningService);
  private dialog = inject(DialogService);
  private toast = inject(ToastService);
  private router = inject(Router);
  readonly parcoursId = input<string>();

  readonly summaries = signal<PlanningSummary[]>([]);
  readonly payload = signal<PlanningPayload | null>(null);
  readonly loading = signal(true);
  readonly loadingPlan = signal(false);
  readonly error = signal('');
  readonly genError = signal<ApiErrorBody | null>(null);
  readonly generating = signal(false);
  readonly view = signal<'semaine' | 'chronologie'>('semaine');
  readonly weekStart = signal<Date>(this.monday(new Date()));
  readonly justDone = signal<number | null>(null);
  readonly busyTask = signal<number | null>(null);
  readonly today = isoDate(new Date());
  readonly joursLong = JOURS;

  readonly current = computed(() => this.summaries().find((s) => String(s.parcours_id) === this.parcoursId()) ?? null);
  readonly plan = computed(() => this.payload()?.planning ?? null);
  readonly progression = computed<Progression | null>(() => this.payload()?.progression ?? null);
  readonly days = computed(() => {
    const p = this.parcoursRaw();
    return p ? Object.keys((p.parametres['disponibilites'] as Record<string, number>) ?? {}).map(Number) : [];
  });
  private parcoursRaw = computed(() => this.plan());

  readonly week = computed<DayColumn[]>(() => {
    const start = this.weekStart();
    const seances = this.plan()?.seances ?? [];
    return Array.from({ length: 7 }, (_, i) => {
      const d = new Date(start);
      d.setDate(start.getDate() + i);
      const iso = isoDate(d);
      return { date: iso, label: JOURS_COURTS[i], dayNum: d.getDate(), isToday: iso === this.today, seances: seances.filter((s) => s.date === iso) };
    });
  });
  readonly weekLabel = computed(() => {
    const s = this.weekStart();
    const e = new Date(s); e.setDate(s.getDate() + 6);
    const f = (d: Date) => d.toLocaleDateString('fr-FR', { day: 'numeric', month: 'long' });
    return `Du ${f(s)} au ${f(e)}`;
  });
  readonly weekMinutes = computed(() => this.week().reduce((sum, d) => sum + d.seances.reduce((a, s) => a + s.duree_estimee, 0), 0));
  readonly timeline = computed(() => {
    const groups = new Map<string, Seance[]>();
    for (const s of this.plan()?.seances ?? []) groups.set(s.date, [...(groups.get(s.date) ?? []), s]);
    return [...groups.entries()].map(([date, seances]) => ({ date, seances, past: date < this.today, isToday: date === this.today }));
  });

  constructor() {
    this.service.summaries().subscribe({
      next: (list) => {
        this.summaries.set(list);
        this.loading.set(false);
        if (!this.parcoursId() && list.length) {
          this.router.navigate(['/planning', list[0].parcours_id], { replaceUrl: true });
        }
      },
      error: (e) => { this.error.set(apiError(e)); this.loading.set(false); },
    });
  }

  ngOnChanges(): void {
    if (this.parcoursId()) this.loadPlan();
  }

  private monday(d: Date): Date {
    const x = new Date(d.getFullYear(), d.getMonth(), d.getDate());
    x.setDate(x.getDate() - ((x.getDay() + 6) % 7));
    return x;
  }

  loadPlan(): void {
    const id = Number(this.parcoursId());
    this.loadingPlan.set(true);
    this.genError.set(null);
    this.service.planning(id).subscribe({
      next: (p) => {
        this.payload.set(p);
        this.loadingPlan.set(false);
        const first = p.planning?.seances.find((s) => s.date >= this.today) ?? p.planning?.seances[0];
        this.weekStart.set(this.monday(first ? new Date(first.date + 'T00:00:00') : new Date()));
      },
      error: (e) => { this.error.set(apiError(e)); this.loadingPlan.set(false); },
    });
  }

  shiftWeek(delta: number): void {
    const d = new Date(this.weekStart());
    d.setDate(d.getDate() + 7 * delta);
    this.weekStart.set(d);
  }
  thisWeek(): void { this.weekStart.set(this.monday(new Date())); }

  // ---------------------------------------------------------------- tasks
  toggleTask(task: Tache, event?: Event): void {
    event?.stopPropagation();
    const next = task.statut === 'terminee' ? 'a_faire' : 'terminee';
    this.busyTask.set(task.id);
    this.service.setTask(task.id, next).subscribe({
      next: (res) => {
        this.busyTask.set(null);
        this.applyTask(res.tache, res.progression);
        if (next === 'terminee') {
          this.justDone.set(task.id);
          setTimeout(() => this.justDone.set(null), 900);
          this.toast.success('Tâche terminée.');
        }
      },
      error: (e) => { this.busyTask.set(null); this.toast.error(apiError(e)); },
    });
  }

  private applyTask(task: Tache, progression: Progression): void {
    this.payload.update((p) => {
      if (!p?.planning) return p;
      const seances = p.planning.seances.map((s) => ({ ...s, taches: s.taches.map((t) => (t.id === task.id ? task : t)) }))
        .map((s) => ({ ...s, minutes_terminees: s.taches.filter((t) => t.statut === 'terminee').reduce((a, t) => a + t.duree_estimee, 0) }));
      const all = seances.flatMap((s) => s.taches);
      const stats = { ...p.planning.statistiques, terminee: all.filter((t) => t.statut === 'terminee').length,
        en_retard: all.filter((t) => t.statut_affiche === 'en_retard').length, a_faire: all.filter((t) => t.statut_affiche === 'a_faire').length,
        en_cours: all.filter((t) => t.statut_affiche === 'en_cours').length };
      return { ...p, progression, planning: { ...p.planning, seances, statistiques: stats } };
    });
    this.summaries.update((l) => l.map((s) => (String(s.parcours_id) === this.parcoursId() ? { ...s, progression } : s)));
  }

  openTask(task: Tache): void {
    this.dialog.open(TaskDialogComponent, task, { width: '520px' }).afterClosed().subscribe((res) => {
      const r = res as { tache: Tache; progression: Progression } | undefined;
      if (r?.tache) this.applyTask(r.tache, r.progression);
    });
  }

  // ---------------------------------------------------------- generation
  editAvailability(): void {
    const c = this.current();
    if (!c) return;
    this.dialog.open(AvailabilityDialogComponent, { parcoursId: c.parcours_id, certificationName: c.certification.nom }, { width: '640px' })
      .afterClosed().subscribe((ok) => { if (ok) { this.refreshSummaries(); this.loadPlan(); } });
  }

  generate(): void {
    const c = this.current();
    if (!c) return;
    const replacing = !!this.plan();
    const run = () => {
      this.generating.set(true);
      this.genError.set(null);
      this.service.generate(c.parcours_id, true).subscribe({
        next: (p) => { this.generating.set(false); this.payload.set(p); this.refreshSummaries(); this.thisWeek();
          this.toast.success(replacing ? 'Nouveau planning généré. Les tâches terminées sont conservées.' : 'Votre planning de révision est prêt.'); },
        error: (e) => { this.generating.set(false); this.genError.set((e?.error ?? { detail: apiError(e) }) as ApiErrorBody);
          this.toast.error(apiError(e, 'La génération a échoué. Vos données précédentes sont conservées.')); },
      });
    };
    if (!replacing) { run(); return; }
    this.dialog.confirm({
      title: 'Régénérer le planning ?', message: 'Une nouvelle version remplacera le planning actuel, qui sera archivé.',
      icon: 'autorenew', tone: 'warning', confirmLabel: 'Régénérer',
      details: ['Les tâches déjà terminées sont conservées dans l’historique.', 'Le travail restant est replanifié à partir de vos disponibilités actuelles.'],
    }).subscribe((ok) => { if (ok) run(); });
  }

  adapt(): void {
    const c = this.current();
    if (!c) return;
    const late = this.plan()?.statistiques.en_retard ?? 0;
    this.dialog.confirm({
      title: 'Adapter le planning ?', message: 'Les tâches non terminées (dont celles en retard) sont réorganisées à partir d’aujourd’hui.',
      icon: 'tune', tone: 'teal', confirmLabel: 'Adapter le planning',
      details: [`${late} tâche(s) en retard seront reprogrammées.`, 'Les tâches terminées restent dans l’historique et comptent dans votre progression.'],
      action: () => this.service.adapt(c.parcours_id, true),
    }).subscribe((res) => {
      if (res && typeof res === 'object') {
        this.payload.set(res as PlanningPayload);
        this.refreshSummaries();
        this.thisWeek();
        this.toast.success('Planning adapté.');
      }
    });
  }

  private refreshSummaries(): void {
    this.service.summaries().subscribe({ next: (l) => this.summaries.set(l), error: () => undefined });
  }

  taskIcon(t: Tache): string {
    return t.type_tache === 'examen_blanc' ? 'quiz' : t.type_tache === 'revision' ? 'replay' : 'menu_book';
  }
}

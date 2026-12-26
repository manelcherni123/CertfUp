import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatTooltipModule } from '@angular/material/tooltip';
import { RouterLink } from '@angular/router';

import { AdminDashboard, AdminStudentRow } from '../core/models/models';
import { DashboardService } from '../core/services/api.services';
import { apiError } from '../core/utils/format';
import { BarChartComponent, BarItem } from '../shared/components/bar-chart.component';
import { DonutChartComponent, DonutItem } from '../shared/components/donut-chart.component';
import { EmptyStateComponent } from '../shared/components/empty-state.component';
import { FrDatePipe, NrPipe, PctPipe } from '../shared/pipes/format.pipes';

type SortKey = 'full_name' | 'certifications_obtenues' | 'certifications_en_cours'
  | 'progression_pourcentage' | 'examens_termines' | 'moyenne_examens';

@Component({
  selector: 'app-admin-dashboard',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterLink, FormsModule, MatButtonModule, MatTooltipModule, BarChartComponent,
            DonutChartComponent, EmptyStateComponent, FrDatePipe, NrPipe, PctPipe],
  templateUrl: './admin-dashboard.component.html',
  styleUrl: './admin-dashboard.component.scss',
})
export class AdminDashboardComponent {
  private service = inject(DashboardService);

  readonly data = signal<AdminDashboard | null>(null);
  readonly loading = signal(true);
  readonly error = signal('');
  readonly q = signal('');
  readonly filter = signal<'all' | 'obtenue' | 'en_cours' | 'aucune'>('all');
  readonly sortKey = signal<SortKey>('progression_pourcentage');
  readonly sortDir = signal<'asc' | 'desc'>('desc');

  constructor() { this.load(); }

  load(): void {
    this.loading.set(true);
    this.error.set('');
    this.service.admin().subscribe({
      next: (d) => { this.data.set(d); this.loading.set(false); },
      error: (e) => { this.error.set(apiError(e)); this.loading.set(false); },
    });
  }

  readonly students = computed(() => {
    const rows = this.data()?.etudiants.performance_table ?? [];
    const needle = this.q().trim().toLowerCase();
    const f = this.filter();
    const filtered = rows.filter((r) => {
      const match = !needle || r.full_name.toLowerCase().includes(needle)
        || r.email.toLowerCase().includes(needle) || (r.filiere ?? '').toLowerCase().includes(needle);
      if (!match) return false;
      if (f === 'obtenue') return r.certifications_obtenues > 0;
      if (f === 'en_cours') return r.certifications_en_cours > 0;
      if (f === 'aucune') return r.total_certifications === 0;
      return true;
    });
    const key = this.sortKey();
    const dir = this.sortDir() === 'asc' ? 1 : -1;
    return [...filtered].sort((a, b) => {
      const av = a[key];
      const bv = b[key];
      if (av === null) return 1;
      if (bv === null) return -1;
      if (typeof av === 'string' && typeof bv === 'string') {
        return av.localeCompare(bv, 'fr') * dir;
      }
      return (Number(av) - Number(bv)) * dir;
    });
  });

  readonly certsPerCert = computed<BarItem[]>(() =>
    (this.data()?.certifications.plus_populaires ?? []).map((c) => ({
      label: `${c.code} — ${c.nom}`, sublabel: c.fournisseur, value: c.total_etudiants,
    })));

  readonly obtainedVsProgress = computed<BarItem[]>(() =>
    (this.data()?.certifications.obtenues_vs_en_cours ?? []).map((c) => ({
      label: `${c.code} — ${c.nom}`, value: c.obtenues, secondary: c.en_cours,
      sublabel: `${c.total_etudiants} inscrit(s)`,
    })));

  readonly certStatusDonut = computed<DonutItem[]>(() =>
    (this.data()?.certifications.status_distribution ?? []).map((s) => ({
      label: s.label, value: s.count, color: this.statusColor(s.statut),
    })));

  readonly requestExamDonut = computed<DonutItem[]>(() =>
    (this.data()?.demandes.examens.distribution ?? []).map((s) => ({
      label: s.label, value: s.count, color: this.statusColor(s.statut),
    })));

  readonly requestCertDonut = computed<DonutItem[]>(() =>
    (this.data()?.demandes.certifications.distribution ?? []).map((s) => ({
      label: s.label, value: s.count, color: this.statusColor(s.statut),
    })));

  readonly examOutcomeDonut = computed<DonutItem[]>(() => {
    const e = this.data()?.examens;
    if (!e) return [];
    return [
      { label: 'Réussis', value: e.tentatives_reussies, color: 'var(--c-success)' },
      { label: 'Non réussis', value: e.tentatives_non_reussies, color: 'var(--c-error)' },
    ];
  });

  setSort(key: SortKey): void {
    if (this.sortKey() === key) {
      this.sortDir.update((d) => d === 'asc' ? 'desc' : 'asc');
    } else {
      this.sortKey.set(key);
      this.sortDir.set(key === 'full_name' ? 'asc' : 'desc');
    }
  }

  sortIcon(key: SortKey): string {
    if (this.sortKey() !== key) return 'swap_vert';
    return this.sortDir() === 'asc' ? 'arrow_upward' : 'arrow_downward';
  }

  statusColor(status: string): string {
    return ({
      obtenue: 'var(--c-success)', en_cours: 'var(--c-royal)', abandonnee: 'var(--c-violet)',
      soumise: 'var(--c-royal)', en_attente: 'var(--c-warning)',
      en_cours_traitement: 'var(--c-violet)', acceptee: 'var(--c-success)', refusee: 'var(--c-error)',
    } as Record<string, string>)[status] ?? 'var(--c-teal)';
  }

  tone(status: string): string {
    return ({
      obtenue: 'success', en_cours: 'royal', abandonnee: 'violet',
      soumise: 'royal', en_attente: 'warning', en_cours_traitement: 'violet',
      acceptee: 'success', refusee: 'error',
    } as Record<string, string>)[status] ?? '';
  }

  trackRow(_i: number, row: AdminStudentRow): number { return row.id; }
}

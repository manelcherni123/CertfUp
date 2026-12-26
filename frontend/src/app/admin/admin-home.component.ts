import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { RouterLink } from '@angular/router';
import { forkJoin } from 'rxjs';

import { AdminDashboard } from '../core/models/models';
import { AdminExamsService, CatalogService, DashboardService, ExamRequestsService, ResultsService } from '../core/services/api.services';
import { AuthService } from '../core/services/auth.service';
import { apiError } from '../core/utils/format';
import { DonutChartComponent, DonutItem } from '../shared/components/donut-chart.component';
import { IllustrationComponent } from '../shared/components/illustration.component';

@Component({
  selector: 'app-admin-home',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterLink, MatButtonModule, IllustrationComponent, DonutChartComponent],
  template: `
    <div class="page">
      <section class="hero">
        <div class="stack-sm">
          <h1>Bonjour {{ auth.currentUser()?.first_name }}.</h1>
          <p class="muted lead">Gérez le catalogue TEK-UP, complétez les fiches et les programmes de formation, et préparez les examens blancs des étudiants.</p>
        </div>
        <app-illustration name="admin" class="ill" />
      </section>
      @if (error()) { <div class="callout error"><span class="material-symbols-rounded">error</span>{{ error() }}</div> }

      <section class="section">
        <div class="section-head">
          <div>
            <p class="eyebrow">Accueil</p>
            <h2>Accès rapides</h2>
          </div>
        </div>

        <div class="subsection">
          <div class="subsection-head">
            <h3>Suivi opérationnel</h3>
            <p class="muted">Les indicateurs clés pour piloter la plateforme au quotidien.</p>
          </div>
          <section class="tiles">
            @for (t of tiles(); track t.label) {
              <a class="tile appear" [routerLink]="t.link" [queryParams]="t.params">
                <span class="material-symbols-rounded" [class]="t.tone">{{ t.icon }}</span>
                <strong>{{ loading() ? '—' : t.value }}</strong><span>{{ t.label }}</span></a>
            }
          </section>
        </div>

        <div class="subsection">
          <div class="subsection-head">
            <h3>Actions rapides</h3>
            <p class="muted">Les actions les plus fréquentes pour administrer le catalogue.</p>
          </div>
          <section class="actions">
            <a class="action card is-interactive" routerLink="/admin/certifications" [queryParams]="{ creer: 1 }">
              <span class="material-symbols-rounded">add_circle</span><div><h3>Ajouter une certification</h3><p class="muted">Créer une fiche absente du relevé TEK-UP.</p></div></a>
            <a class="action card is-interactive" routerLink="/admin/certifications" [queryParams]="{ verification: 'partiel' }">
              <span class="material-symbols-rounded">edit_note</span><div><h3>Compléter les fiches</h3><p class="muted">Ajouter description, programme et ressources aux fiches partielles.</p></div></a>
            <a class="action card is-interactive" routerLink="/admin/examens-blancs/nouveau">
              <span class="material-symbols-rounded">quiz</span><div><h3>Créer un examen blanc</h3><p class="muted">Questions, options et bonnes réponses.</p></div></a>
          </section>
        </div>
      </section>

      <section class="section">
        <div class="section-head">
          <div>
            <p class="eyebrow">Vue d'ensemble</p>
            <h2>Statistiques de l'application</h2>
          </div>
        </div>

        <div class="stats-grid">
          @for (s of appStats(); track s.label) {
            <div class="stat-card">
              <span class="material-symbols-rounded icon" [class]="s.tone">{{ s.icon }}</span>
              <div>
                <strong>{{ statsLoading() ? '—' : s.value }}</strong>
                <span>{{ s.label }}</span>
              </div>
            </div>
          }
        </div>

        <div class="two-col">
          <div class="panel">
            <div class="section-head">
              <div>
                <p class="eyebrow">Performance</p>
                <h2>Étudiants et examens</h2>
              </div>
            </div>
            <div class="perf-grid">
              <div class="perf-item">
                <span class="material-symbols-rounded teal">school</span>
                <div>
                  <strong>{{ statsLoading() ? '—' : dash()?.examens?.etudiants_ayant_reussi_au_moins_un_examen ?? 0 }}</strong>
                  <span>Étudiants ayant réussi au moins un examen</span>
                </div>
              </div>
              <div class="perf-item">
                <span class="material-symbols-rounded warn">person_off</span>
                <div>
                  <strong>{{ statsLoading() ? '—' : dash()?.examens?.etudiants_n_ayant_jamais_reussi ?? 0 }}</strong>
                  <span>Étudiants n'ayant jamais réussi d'examen</span>
                </div>
              </div>
              <div class="perf-item highlight">
                <span class="material-symbols-rounded royal">percent</span>
                <div>
                  <strong>{{ statsLoading() ? '—' : ((dash()?.examens?.taux_reussite_tentatives ?? 0) + ' %') }}</strong>
                  <span>Taux de réussite global aux examens blancs</span>
                </div>
              </div>
            </div>
            <p class="muted note">Calculé sur les tentatives terminées (réussies / tentatives corrigées).</p>
          </div>

          <div class="panel">
            <div class="section-head">
              <div>
                <p class="eyebrow">Demandes d'examen</p>
                <h2>Aperçu des demandes</h2>
              </div>
            </div>
            @if (requestDonut().length) {
              <app-donut-chart [title]="'Répartition des demandes'" [items]="requestDonut()" />
            } @else {
              <p class="muted empty-chart">{{ statsLoading() ? 'Chargement…' : 'Aucune demande d\'examen pour le moment.' }}</p>
            }
          </div>
        </div>
      </section>
    </div>
  `,
  styles: `
    .hero { display: grid; grid-template-columns: 1fr 220px; gap: var(--sp-5); align-items: center; margin-bottom: var(--sp-5); }
    .lead { font-size: var(--fs-lg); max-width: 60ch; }
    .section { margin-bottom: var(--sp-6, 2rem); }
    .section-head { display: flex; justify-content: space-between; align-items: flex-end; gap: var(--sp-3); margin-bottom: var(--sp-3); flex-wrap: wrap; }
    .eyebrow { margin: 0 0 4px; font-size: var(--fs-xs); font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: var(--c-royal); }
    .section h2 { margin: 0; font-size: clamp(1.15rem, 2vw, 1.5rem); }
    .subsection { margin-bottom: var(--sp-4); }
    .subsection:last-child { margin-bottom: 0; }
    .subsection-head { margin-bottom: var(--sp-3); }
    .subsection-head h3 { margin: 0 0 2px; font-size: var(--fs-lg); color: var(--text-title); }
    .subsection-head p { margin: 0; font-size: var(--fs-sm); }
    .tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: var(--sp-3); }
    .tile { display: grid; gap: 2px; padding: var(--sp-4); background: var(--surface); border: 1px solid var(--border); border-radius: var(--r-md); text-decoration: none; color: inherit;
      transition: border-color var(--dur), transform var(--dur); &:hover { border-color: var(--c-royal); transform: translateY(-1px); }
      > .material-symbols-rounded { width: 40px; height: 40px; border-radius: var(--r-sm); display: grid; place-items: center; margin-bottom: 8px; }
      strong { font-family: var(--font-display); font-size: var(--fs-2xl); color: var(--text-title); line-height: 1.1; } span { color: var(--text-muted); font-size: var(--fs-sm); } }
    .actions { display: grid; grid-template-columns: repeat(3, 1fr); gap: var(--sp-3); }
    .action { display: flex; gap: 14px; text-decoration: none; color: inherit; > .material-symbols-rounded { color: var(--c-royal); font-size: 28px; } }
    .stats-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: var(--sp-3); margin-bottom: var(--sp-4); max-width: 760px; }
    .stat-card { display: flex; gap: 14px; align-items: center; padding: var(--sp-4); background: var(--surface); border: 1px solid var(--border); border-radius: var(--r-md); color: inherit;
      strong { display: block; font-family: var(--font-display); font-size: var(--fs-2xl); color: var(--text-title); line-height: 1.1; }
      span:last-child { color: var(--text-muted); font-size: var(--fs-sm); } }
    .icon { width: 44px; height: 44px; border-radius: var(--r-sm); display: grid; place-items: center; flex-shrink: 0; }
    .royal { background: var(--c-royal-soft); color: var(--c-royal); } .teal { background: var(--c-teal-soft); color: var(--c-teal); }
    .violet { background: var(--c-violet-soft); color: var(--c-violet); } .warn { background: var(--c-warning-soft); color: var(--c-warning); }
    .two-col { display: grid; grid-template-columns: minmax(0, 1.2fr) minmax(0, .8fr); gap: var(--sp-4); align-items: stretch; }
    .panel { background: var(--surface); border: 1px solid var(--border); border-radius: var(--r-md); padding: var(--sp-4); min-width: 0; }
    .perf-grid { display: grid; gap: var(--sp-3); }
    .perf-item { display: flex; gap: 14px; align-items: flex-start; padding: var(--sp-3); border-radius: var(--r-sm); background: var(--surface-2, rgba(0,0,0,.015)); border: 1px solid var(--border);
      .material-symbols-rounded { width: 40px; height: 40px; border-radius: var(--r-sm); display: grid; place-items: center; flex-shrink: 0; }
      strong { display: block; font-family: var(--font-display); font-size: 1.5rem; color: var(--text-title); line-height: 1.1; }
      span:last-child { color: var(--text-muted); font-size: var(--fs-sm); line-height: 1.4; } }
    .perf-item.highlight { background: linear-gradient(180deg, var(--c-royal-soft), transparent); }
    .note { margin: var(--sp-3) 0 0; font-size: var(--fs-xs); }
    .empty-chart { margin: var(--sp-4) 0; }
    @media (max-width: 1100px) { .two-col { grid-template-columns: 1fr; } }
    @media (max-width: 960px) { .tiles { grid-template-columns: repeat(2, 1fr); } .actions { grid-template-columns: 1fr; } .hero { grid-template-columns: 1fr; } .ill { display: none; } }
    @media (max-width: 640px) { .stats-grid { grid-template-columns: 1fr; } .tiles { grid-template-columns: 1fr; } }
  `,
})
export class AdminHomeComponent {
  readonly auth = inject(AuthService);
  private catalog = inject(CatalogService);
  private exams = inject(AdminExamsService);
  private requests = inject(ExamRequestsService);
  private results = inject(ResultsService);
  private dashboard = inject(DashboardService);
  readonly loading = signal(true);
  readonly statsLoading = signal(true);
  readonly error = signal('');
  readonly dash = signal<AdminDashboard | null>(null);
  readonly tiles = signal<{ label: string; value: number; icon: string; tone: string; link: string; params?: Record<string, string> }[]>([]);

  readonly appStats = computed(() => {
    const d = this.dash();
    return [
      { label: 'Étudiants inscrits', value: d?.general.total_students ?? 0, icon: 'groups', tone: 'royal' },
      { label: "Total des demandes d'examen", value: d?.general.total_exam_requests ?? 0, icon: 'assignment', tone: 'violet' },
    ];
  });

  readonly requestDonut = computed<DonutItem[]>(() => {
    const d = this.dash()?.demandes.examens;
    if (!d) return [];
    const items: DonutItem[] = [
      { label: 'En attente', value: d.en_attente, color: 'var(--c-warning)' },
      { label: 'Acceptées', value: d.acceptee, color: 'var(--c-success)' },
      { label: 'Refusées', value: d.refusee, color: 'var(--c-error)' },
    ];
    return items.filter((i) => i.value > 0);
  });

  constructor() {
    forkJoin({
      actives: this.catalog.list({ statut: 'actif', page_size: 1 }),
      verifiees: this.catalog.list({ statut: 'actif', statut_verification: 'verifie', page_size: 1 }),
      partielles: this.catalog.list({ statut: 'actif', statut_verification: 'partiel', page_size: 1 }),
      exams: this.exams.list(),
      demandes: this.requests.adminList('en_attente'),
      resultats: this.results.adminList({ statut: 'en_attente' }),
    }).subscribe({
      next: (r) => {
        this.tiles.set([
          { label: 'Certifications actives', value: r.actives.count, icon: 'workspace_premium', tone: 'royal', link: '/admin/certifications' },
          { label: 'Fiches vérifiées', value: r.verifiees.count, icon: 'verified', tone: 'teal', link: '/admin/certifications', params: { verification: 'verifie' } },
          { label: 'Fiches à compléter', value: r.partielles.count, icon: 'edit_note', tone: 'warn', link: '/admin/certifications', params: { verification: 'partiel' } },
          { label: 'Examens blancs', value: r.exams.count, icon: 'quiz', tone: 'violet', link: '/admin/examens-blancs' },
          { label: "Demandes en attente", value: r.demandes.count, icon: 'fact_check', tone: 'royal', link: '/admin/demandes', params: { statut: 'en_attente' } },
          { label: 'Résultats à valider', value: r.resultats.count, icon: 'verified_user', tone: 'warn', link: '/admin/resultats', params: { statut: 'en_attente' } },
        ]);
        this.loading.set(false);
      },
      error: (e) => { this.error.set(apiError(e)); this.loading.set(false); },
    });

    this.dashboard.admin().subscribe({
      next: (d) => { this.dash.set(d); this.statsLoading.set(false); },
      error: (e) => { this.error.set(apiError(e)); this.statsLoading.set(false); },
    });
  }
}

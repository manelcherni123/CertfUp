import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { RouterLink } from '@angular/router';
import { forkJoin } from 'rxjs';

import { AdminExamsService, CatalogService, ExamRequestsService, ResultsService } from '../core/services/api.services';
import { AuthService } from '../core/services/auth.service';
import { apiError } from '../core/utils/format';
import { IllustrationComponent } from '../shared/components/illustration.component';

@Component({
  selector: 'app-admin-home',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterLink, MatButtonModule, IllustrationComponent],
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
      <section class="tiles">
        @for (t of tiles(); track t.label) {
          <a class="tile appear" [routerLink]="t.link" [queryParams]="t.params">
            <span class="material-symbols-rounded" [class]="t.tone">{{ t.icon }}</span>
            <strong>{{ loading() ? '…' : t.value }}</strong><span>{{ t.label }}</span></a>
        }
      </section>
      <section class="actions">
        <a class="action card is-interactive" routerLink="/admin/certifications" [queryParams]="{ creer: 1 }">
          <span class="material-symbols-rounded">add_circle</span><div><h3>Ajouter une certification</h3><p class="muted">Créer une fiche absente du relevé TEK-UP.</p></div></a>
        <a class="action card is-interactive" routerLink="/admin/certifications" [queryParams]="{ verification: 'partiel' }">
          <span class="material-symbols-rounded">edit_note</span><div><h3>Compléter les fiches</h3><p class="muted">Ajouter description, programme et ressources aux fiches partielles.</p></div></a>
        <a class="action card is-interactive" routerLink="/admin/examens-blancs/nouveau">
          <span class="material-symbols-rounded">quiz</span><div><h3>Créer un examen blanc</h3><p class="muted">Questions, options et bonnes réponses.</p></div></a>
      </section>
    </div>
  `,
  styles: `
    .hero { display: grid; grid-template-columns: 1fr 220px; gap: var(--sp-5); align-items: center; margin-bottom: var(--sp-5); }
    .lead { font-size: var(--fs-lg); max-width: 60ch; }
    .tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: var(--sp-3); margin-bottom: var(--sp-5); }
    .tile { display: grid; gap: 2px; padding: var(--sp-4); background: var(--surface); border: 1px solid var(--border); border-radius: var(--r-md); text-decoration: none; color: inherit;
      transition: border-color var(--dur); &:hover { border-color: var(--c-royal); }
      > .material-symbols-rounded { width: 40px; height: 40px; border-radius: var(--r-sm); display: grid; place-items: center; margin-bottom: 8px; }
      .royal { background: var(--c-royal-soft); color: var(--c-royal); } .teal { background: var(--c-teal-soft); color: var(--c-teal); }
      .violet { background: var(--c-violet-soft); color: var(--c-violet); } .warn { background: var(--c-warning-soft); color: var(--c-warning); }
      strong { font-family: var(--font-display); font-size: var(--fs-2xl); color: var(--text-title); line-height: 1.1; } span { color: var(--text-muted); font-size: var(--fs-sm); } }
    .actions { display: grid; grid-template-columns: repeat(3, 1fr); gap: var(--sp-3); }
    .action { display: flex; gap: 14px; text-decoration: none; color: inherit; > .material-symbols-rounded { color: var(--c-royal); font-size: 28px; } }
    @media (max-width: 960px) { .tiles { grid-template-columns: repeat(2, 1fr); } .actions { grid-template-columns: 1fr; } .hero { grid-template-columns: 1fr; } .ill { display: none; } }
  `,
})
export class AdminHomeComponent {
  readonly auth = inject(AuthService);
  private catalog = inject(CatalogService);
  private exams = inject(AdminExamsService);
  private requests = inject(ExamRequestsService);
  private results = inject(ResultsService);
  readonly loading = signal(true);
  readonly error = signal('');
  readonly tiles = signal<{ label: string; value: number; icon: string; tone: string; link: string; params?: Record<string, string> }[]>([]);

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
  }
}

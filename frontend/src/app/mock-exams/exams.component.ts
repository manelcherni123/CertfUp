import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatTabsModule } from '@angular/material/tabs';
import { Router, RouterLink } from '@angular/router';

import { ExamenEtudiant, Tentative } from '../core/models/models';
import { ExamsService } from '../core/services/api.services';
import { DialogService } from '../core/services/dialog.service';
import { apiError } from '../core/utils/format';
import { CertVisualComponent } from '../shared/components/cert-visual.component';
import { EmptyStateComponent } from '../shared/components/empty-state.component';
import { FrDatePipe, PctPipe } from '../shared/pipes/format.pipes';
import { ExamStartDialogComponent } from './exam-start-dialog.component';

@Component({
  selector: 'app-exams',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterLink, MatButtonModule, MatTabsModule, CertVisualComponent, EmptyStateComponent, FrDatePipe, PctPipe],
  template: `
    <div class="page">
      <header class="page-head"><div class="page-head__text"><h1>Mes examens blancs</h1>
        <p class="page-head__lead">Entraînez-vous en conditions réelles sur les certifications de votre parcours. La correction est calculée par le serveur à la soumission.</p></div></header>

      <mat-tab-group animationDuration="200ms" mat-stretch-tabs="false">
        <mat-tab [label]="'Disponibles (' + exams().length + ')'">
          <div class="tab">
            @if (loading()) { @for (i of [1, 2]; track i) { <div class="skeleton" style="height: 130px"></div> } }
            @else if (error()) { <app-empty-state illustration="error" title="Chargement impossible" [text]="error()"><button mat-flat-button type="button" (click)="load()">Réessayer</button></app-empty-state> }
            @else if (!exams().length) {
              <app-empty-state illustration="exams" title="Aucun examen blanc disponible"
                text="Les examens blancs sont proposés pour les certifications de votre parcours. Commencez une certification qui dispose d'un examen blanc.">
                <a mat-flat-button routerLink="/certifications" [queryParams]="{}">Explorer le catalogue</a>
              </app-empty-state>
            } @else {
              <div class="exams">
                @for (e of exams(); track e.id) {
                  <article class="exam appear">
                    <app-cert-visual class="exam__visual" [domain]="e.certification.domaine" [provider]="e.certification.fournisseur" [code]="e.certification.code" />
                    <div class="exam__body">
                      <span class="subtle">{{ e.certification.nom }}</span>
                      <h3>{{ e.titre }}</h3>
                      <div class="facts">
                        <span><span class="material-symbols-rounded">help</span>{{ e.nb_questions }} questions</span>
                        <span><span class="material-symbols-rounded">timer</span>{{ e.duree_minutes }} min</span>
                        <span><span class="material-symbols-rounded">flag</span>Réussite à {{ e.note_reussite }} %</span>
                      </div>
                      <div class="stat-line">
                        @if (e.statistiques.nb_tentatives) {
                          <span>{{ e.statistiques.nb_tentatives }} tentative(s), meilleur score <strong>{{ e.statistiques.meilleur_pourcentage | pct }} %</strong></span>
                          @if (e.statistiques.reussites) { <span class="badge success">Réussi</span> }
                        } @else { <span class="subtle">Pas encore tenté</span> }
                      </div>
                      <div class="row">
                        @if (e.statistiques.tentative_en_cours) {
                          <a mat-flat-button [routerLink]="['/examens/tentatives', e.statistiques.tentative_en_cours]"><span class="material-symbols-rounded">play_arrow</span>Reprendre</a>
                        } @else {
                          <button mat-flat-button type="button" (click)="open(e)"><span class="material-symbols-rounded">play_arrow</span>Commencer</button>
                        }
                        @if (e.statistiques.derniere_tentative) {
                          <a mat-button [routerLink]="['/examens/tentatives', e.statistiques.derniere_tentative.id]">Dernière correction</a>
                        }
                      </div>
                    </div>
                  </article>
                }
              </div>
            }
          </div>
        </mat-tab>
        <mat-tab [label]="'Historique (' + attempts().length + ')'">
          <div class="tab">
            @if (!attempts().length) { <p class="muted">Aucune tentative pour le moment.</p> }
            @else {
              <div class="table-wrap"><table class="cu-table">
                <thead><tr><th>Examen</th><th>Date</th><th>Score</th><th>Résultat</th><th><span class="sr-only">Actions</span></th></tr></thead>
                <tbody>@for (a of attempts(); track a.id) {
                  <tr><td><strong>{{ a.examen.titre }}</strong><br /><span class="subtle">{{ a.examen.certification.nom }}</span></td>
                    <td>{{ (a.date_soumission || a.date_debut) | frDate: 'time' }}</td>
                    <td>@if (a.score !== null) { {{ a.score }} / {{ a.score_max }} ({{ a.pourcentage | pct }} %) } @else { — }</td>
                    <td><span class="badge" [class.success]="a.statut === 'reussi'" [class.error]="a.statut === 'non_reussi'" [class.royal]="a.statut === 'en_cours'">{{ a.statut_label }}</span>
                      @if (a.soumise_automatiquement) { <span class="subtle"> (temps écoulé)</span> }</td>
                    <td><a mat-button [routerLink]="['/examens/tentatives', a.id]">{{ a.statut === 'en_cours' ? 'Reprendre' : 'Voir la correction' }}</a></td></tr>
                }</tbody></table></div>
            }
          </div>
        </mat-tab>
      </mat-tab-group>
    </div>
  `,
  styles: `
    .tab { padding: var(--sp-4) 0; display: grid; gap: var(--sp-3); }
    .exams { display: grid; grid-template-columns: repeat(auto-fill, minmax(420px, 1fr)); gap: var(--sp-3); }
    .exam { display: grid; grid-template-columns: 150px 1fr; background: var(--surface); border: 1px solid var(--border); border-radius: var(--r-md); overflow: hidden; }
    .exam__visual { height: 100%; aspect-ratio: auto !important; }
    .exam__body { padding: var(--sp-4); display: grid; gap: 8px; }
    .facts { display: flex; gap: 14px; flex-wrap: wrap; font-size: var(--fs-sm); color: var(--text-muted);
      span { display: inline-flex; gap: 4px; align-items: center; } .material-symbols-rounded { font-size: 17px; color: var(--c-violet); } }
    .stat-line { display: flex; gap: 8px; align-items: center; font-size: var(--fs-sm); }
    .row .material-symbols-rounded { font-size: 19px; margin-right: 2px; }
    @media (max-width: 560px) { .exams { grid-template-columns: 1fr; } .exam { grid-template-columns: 1fr; } .exam__visual { aspect-ratio: 32/9 !important; } }
  `,
})
export class ExamsComponent {
  private service = inject(ExamsService);
  private dialog = inject(DialogService);
  private router = inject(Router);
  readonly exams = signal<ExamenEtudiant[]>([]);
  readonly attempts = signal<Tentative[]>([]);
  readonly loading = signal(true);
  readonly error = signal('');

  constructor() { this.load(); }

  load(): void {
    this.loading.set(true);
    this.service.list().subscribe({
      next: (l) => { this.exams.set(l); this.loading.set(false); },
      error: (e) => { this.error.set(apiError(e)); this.loading.set(false); },
    });
    this.service.attempts().subscribe({ next: (l) => this.attempts.set(l), error: () => undefined });
  }

  open(e: ExamenEtudiant): void {
    this.dialog.open(ExamStartDialogComponent, e, { width: '540px' }).afterClosed().subscribe((attempt) => {
      const a = attempt as Tentative | undefined;
      if (a?.id) this.router.navigate(['/examens/tentatives', a.id]);
    });
  }
}

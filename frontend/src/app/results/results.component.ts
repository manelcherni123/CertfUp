import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { RouterLink } from '@angular/router';

import { ResultatDeclare } from '../core/models/models';
import { ResultsService } from '../core/services/api.services';
import { DialogService } from '../core/services/dialog.service';
import { ToastService } from '../core/services/toast.service';
import { apiError } from '../core/utils/format';
import { CertVisualComponent } from '../shared/components/cert-visual.component';
import { EmptyStateComponent } from '../shared/components/empty-state.component';
import { FrDatePipe } from '../shared/pipes/format.pipes';
import { DeclareResultDialogComponent } from './declare-result-dialog.component';

@Component({
  selector: 'app-results',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterLink, MatButtonModule, CertVisualComponent, EmptyStateComponent, FrDatePipe],
  template: `
    <div class="page">
      <header class="page-head">
        <div class="page-head__text"><h1>Mes résultats d'examen</h1>
          <p class="page-head__lead">Déclarez le résultat obtenu à l'examen officiel d'une certification en cours, puis suivez sa validation par l'administration.</p></div>
        <div class="page-head__actions"><button mat-flat-button type="button" (click)="create()"><span class="material-symbols-rounded">add</span>Déclarer un résultat</button></div>
      </header>

      @if (loading()) { @for (i of [1, 2]; track i) { <div class="skeleton" style="height:110px;margin-bottom:10px"></div> } }
      @else if (error()) { <app-empty-state illustration="error" title="Chargement impossible" [text]="error()"><button mat-flat-button type="button" (click)="load()">Réessayer</button></app-empty-state> }
      @else if (!items().length) {
        <app-empty-state illustration="requests" title="Aucun résultat déclaré"
          text="Après avoir passé votre examen officiel, déclarez ici le résultat obtenu pour que l'administration le valide.">
          <button mat-flat-button type="button" (click)="create()">Déclarer un résultat</button>
          <a mat-stroked-button routerLink="/parcours">Voir mon parcours</a>
        </app-empty-state>
      } @else {
        <div class="filters row">
          <button type="button" class="chip-toggle" [class.is-on]="!statut()" (click)="statut.set('')">Tous ({{ items().length }})</button>
          @for (s of statuts(); track s.value) {
            @if (countBy(s.value)) { <button type="button" class="chip-toggle" [class.is-on]="statut() === s.value" (click)="statut.set(s.value)">{{ s.label }} ({{ countBy(s.value) }})</button> }
          }
        </div>
        <div class="list">
          @for (r of filtered(); track r.id) {
            <article class="res appear">
              <app-cert-visual size="mini" [domain]="r.certification.domaine" [provider]="r.certification.fournisseur" [code]="r.certification.code" />
              <div class="res__main">
                <div class="row"><strong class="ref">{{ r.reference || ('Résultat #' + r.id) }}</strong>
                  <span class="badge" [class]="tone(r.statut)">{{ r.statut_label }}</span>
                  <span class="badge" [class]="r.issue === 'reussi' ? 'success' : 'error'">{{ r.issue_label }}</span></div>
                <a [routerLink]="['/certifications', r.certification.id]" class="res__cert">{{ r.certification.nom }}</a>
                <span class="subtle">Examen du {{ r.date_examen | frDate }} · déclaré le {{ r.date_declaration | frDate: 'time' }}@if (r.demande_reference) { · demande {{ r.demande_reference }}}</span>
                @if (r.commentaire_administration) { <p class="note"><span class="subtle">Administration :</span> {{ r.commentaire_administration }}</p> }
              </div>
              <div class="res__side">
                <span class="subtle">Score déclaré</span>
                <strong>{{ r.score !== null ? (r.score + ' / 100') : 'Non renseigné' }}</strong>
                @if (r.reference_attestation) { <span class="subtle">Attestation : {{ r.reference_attestation }}</span> }
                @if (r.justificatif_url) {
                  <button type="button" class="doc-link" (click)="openJustificatif(r)">
                    <span class="material-symbols-rounded">description</span>Voir le justificatif
                  </button>
                  <span class="subtle">{{ r.justificatif_nom }} · {{ formatSize(r.justificatif_taille) }}</span>
                }
              </div>
            </article>
          }
        </div>
      }
    </div>
  `,
  styles: `
    .page-head__actions .material-symbols-rounded { font-size: 19px; margin-right: 4px; }
    .filters { margin-bottom: var(--sp-4); }
    .list { display: grid; gap: 10px; }
    .res { display: grid; grid-template-columns: auto 1fr auto; gap: var(--sp-4); padding: var(--sp-4); background: var(--surface); border: 1px solid var(--border); border-radius: var(--r-md); }
    .res__main { display: grid; gap: 4px; min-width: 0; }
    .ref { font-family: var(--font-display); color: var(--text-title); }
    .res__cert { font-weight: 600; text-decoration: none; }
    .res__side { display: grid; align-content: start; justify-items: end; text-align: right; font-size: var(--fs-sm); gap: 2px; }
    .doc-link { display: inline-flex; align-items: center; gap: 4px; margin-top: 6px; padding: 5px 9px; border: 1px solid var(--border-strong); border-radius: var(--r-sm);
      background: var(--surface-2); color: var(--c-royal); font: inherit; font-size: var(--fs-xs); cursor: pointer;
      &:hover { border-color: var(--c-royal); } .material-symbols-rounded { font-size: 16px; } }
    .note { margin: 6px 0 0; font-size: var(--fs-sm); }
    @media (max-width: 720px) { .res { grid-template-columns: auto 1fr; } .res__side { grid-column: span 2; text-align: left; } }
  `,
})
export class ResultsComponent {
  private service = inject(ResultsService);
  private dialog = inject(DialogService);
  private toast = inject(ToastService);
  readonly items = signal<ResultatDeclare[]>([]);
  readonly statuts = signal<{ value: string; label: string }[]>([]);
  readonly statut = signal('');
  readonly loading = signal(true);
  readonly error = signal('');
  readonly filtered = computed(() => this.items().filter((r) => !this.statut() || r.statut === this.statut()));

  constructor() { this.load(); }

  load(): void {
    this.loading.set(true);
    this.error.set('');
    this.service.list().subscribe({
      next: (r) => { this.items.set(r.results); this.statuts.set(r.statuts); this.loading.set(false); },
      error: (e) => { this.error.set(apiError(e)); this.loading.set(false); },
    });
  }

  countBy(s: string): number { return this.items().filter((r) => r.statut === s).length; }

  create(): void {
    this.dialog.open(DeclareResultDialogComponent, undefined, { width: '640px' }).afterClosed().subscribe((d) => {
      const created = d as ResultatDeclare | undefined;
      if (created?.reference) { this.toast.success(`Résultat ${created.reference} déclaré, en attente de validation.`); }
      this.load();
    });
  }

  openJustificatif(r: ResultatDeclare): void {
    this.service.justificatif(false, r.id).subscribe({
      next: (blob) => {
        const url = URL.createObjectURL(blob);
        window.open(url, '_blank', 'noopener');
        setTimeout(() => URL.revokeObjectURL(url), 60_000);
      },
      error: (e) => this.toast.error(apiError(e, 'Impossible d’ouvrir le justificatif.')),
    });
  }

  formatSize(bytes: number | null): string {
    if (bytes === null) return '';
    if (bytes < 1024) return `${bytes} o`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} Ko`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} Mo`;
  }

  tone(s: string): string {
    return ({ en_attente: 'warning', valide: 'success', refuse: 'error' } as Record<string, string>)[s] ?? '';
  }
}

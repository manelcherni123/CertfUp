import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatExpansionModule } from '@angular/material/expansion';
import { RouterLink } from '@angular/router';

import { DemandeExamen } from '../core/models/models';
import { ExamRequestsService } from '../core/services/api.services';
import { DialogService } from '../core/services/dialog.service';
import { ToastService } from '../core/services/toast.service';
import { apiError } from '../core/utils/format';
import { CertVisualComponent } from '../shared/components/cert-visual.component';
import { EmptyStateComponent } from '../shared/components/empty-state.component';
import { FrDatePipe } from '../shared/pipes/format.pipes';
import { RequestDialogComponent } from './request-dialog.component';

const STEPS = ['soumise', 'en_attente', 'en_cours_traitement', 'decision'];

@Component({
  selector: 'app-requests',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterLink, MatButtonModule, MatExpansionModule, CertVisualComponent, EmptyStateComponent, FrDatePipe],
  template: `
    <div class="page">
      <header class="page-head">
        <div class="page-head__text"><h1>Mes demandes d'examen</h1>
          <p class="page-head__lead">Demandez le passage de l'examen officiel d'une certification en cours et suivez son statut réel.
            Le traitement par l'administration sera disponible au Sprint 3 : aucun statut n'est simulé.</p></div>
        <div class="page-head__actions"><button mat-flat-button type="button" (click)="create()"><span class="material-symbols-rounded">add</span>Nouvelle demande</button></div>
      </header>

      @if (loading()) { @for (i of [1, 2]; track i) { <div class="skeleton" style="height: 110px; margin-bottom: 10px"></div> } }
      @else if (error()) { <app-empty-state illustration="error" title="Chargement impossible" [text]="error()"><button mat-flat-button type="button" (click)="load()">Réessayer</button></app-empty-state> }
      @else if (!items().length) {
        <app-empty-state illustration="requests" title="Aucune demande pour le moment"
          text="Quand vous vous sentez prêt(e), demandez le passage de l'examen officiel d'une certification en cours.">
          <button mat-flat-button type="button" (click)="create()">Faire une demande</button>
          <a mat-stroked-button routerLink="/parcours">Voir mon parcours</a>
        </app-empty-state>
      } @else {
        <div class="filters row">
          <button type="button" class="chip-toggle" [class.is-on]="!statut()" (click)="statut.set('')">Toutes ({{ items().length }})</button>
          @for (s of statuts(); track s.value) {
            @if (countBy(s.value)) { <button type="button" class="chip-toggle" [class.is-on]="statut() === s.value" (click)="statut.set(s.value)">{{ s.label }} ({{ countBy(s.value) }})</button> }
          }
        </div>
        <div class="list">
          @for (d of filtered(); track d.id) {
            <article class="req appear">
              <app-cert-visual size="mini" [domain]="d.certification.domaine" [provider]="d.certification.fournisseur" [code]="d.certification.code" />
              <div class="req__main">
                <div class="row"><strong class="ref">{{ d.reference }}</strong><span class="badge" [class]="tone(d.statut)">{{ d.statut_label }}</span></div>
                <a [routerLink]="['/certifications', d.certification.id]" class="req__cert">{{ d.certification.nom }}</a>
                <span class="subtle">Code {{ d.code_certification }}, demandée le {{ d.date_demande | frDate }}, mise à jour le {{ d.date_mise_a_jour | frDate: 'time' }}</span>
                <ol class="stepper" [attr.aria-label]="'Avancement : ' + d.statut_label">
                  @for (s of steps; track s; let i = $index) {
                    <li [class.done]="stepIndex(d) > i" [class.current]="stepIndex(d) === i" [class.refused]="i === 3 && d.statut === 'refusee'">
                      <span class="dot"></span>{{ stepLabel(s, d) }}</li>
                  }
                </ol>
              </div>
              <div class="req__side">
                <span class="subtle">Date souhaitée</span><strong>{{ d.date_souhaitee ? (d.date_souhaitee | frDate) : 'Non précisée' }}</strong>
              </div>
              @if (d.informations_complementaires || d.commentaire_administration || d.historique.length > 1) {
                <mat-expansion-panel class="req__more">
                  <mat-expansion-panel-header><mat-panel-title>Détails et historique</mat-panel-title></mat-expansion-panel-header>
                  @if (d.informations_complementaires) { <p><span class="subtle">Vos informations :</span> {{ d.informations_complementaires }}</p> }
                  @if (d.commentaire_administration) { <p><span class="subtle">Commentaire de l'administration :</span> {{ d.commentaire_administration }}</p> }
                  <ul class="hist">@for (h of d.historique; track h.id) { <li><strong>{{ h.nouveau_statut_label }}</strong> <span class="subtle">le {{ h.date | frDate: 'time' }}</span>@if (h.commentaire) {, {{ h.commentaire }}}</li> }</ul>
                </mat-expansion-panel>
              }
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
    .req { display: grid; grid-template-columns: auto 1fr auto; gap: var(--sp-4); padding: var(--sp-4); background: var(--surface); border: 1px solid var(--border); border-radius: var(--r-md); }
    .req__main { display: grid; gap: 4px; min-width: 0; }
    .ref { font-family: var(--font-display); color: var(--text-title); letter-spacing: .01em; }
    .req__cert { font-weight: 600; text-decoration: none; }
    .req__side { display: grid; align-content: start; text-align: right; font-size: var(--fs-sm); }
    .req__more { grid-column: 1 / -1; margin: 0; }
    .stepper { list-style: none; display: flex; gap: 0; padding: 0; margin: 10px 0 0; flex-wrap: wrap; }
    .stepper li { display: flex; align-items: center; gap: 6px; font-size: var(--fs-xs); color: var(--text-subtle); padding-right: 22px; position: relative; }
    .stepper li:not(:last-child)::after { content: ''; position: absolute; right: 6px; top: 50%; width: 10px; height: 2px; background: var(--border-strong); }
    .dot { width: 10px; height: 10px; border-radius: 50%; background: var(--surface-3); border: 2px solid var(--border-strong); }
    .stepper li.done { color: var(--text-muted); } .stepper li.done .dot { background: var(--c-teal); border-color: var(--c-teal); }
    .stepper li.current { color: var(--c-royal); font-weight: 700; } .stepper li.current .dot { background: var(--c-royal); border-color: var(--c-royal); box-shadow: 0 0 0 4px var(--c-royal-soft); }
    .stepper li.refused .dot { background: var(--c-error); border-color: var(--c-error); }
    .hist { padding-left: 18px; margin: 6px 0 0; font-size: var(--fs-sm); display: grid; gap: 4px; }
    @media (max-width: 720px) { .req { grid-template-columns: auto 1fr; } .req__side { grid-column: span 2; text-align: left; } }
  `,
})
export class RequestsComponent {
  private service = inject(ExamRequestsService);
  private dialog = inject(DialogService);
  private toast = inject(ToastService);
  readonly items = signal<DemandeExamen[]>([]);
  readonly statuts = signal<{ value: string; label: string }[]>([]);
  readonly statut = signal('');
  readonly loading = signal(true);
  readonly error = signal('');
  readonly steps = STEPS;
  readonly filtered = computed(() => this.items().filter((d) => !this.statut() || d.statut === this.statut()));

  constructor() { this.load(); }

  load(): void {
    this.loading.set(true);
    this.service.list().subscribe({
      next: (r) => { this.items.set(r.results); this.statuts.set(r.statuts); this.loading.set(false); },
      error: (e) => { this.error.set(apiError(e)); this.loading.set(false); },
    });
  }

  countBy(s: string): number { return this.items().filter((d) => d.statut === s).length; }

  create(): void {
    this.dialog.open(RequestDialogComponent, undefined, { width: '640px' }).afterClosed().subscribe((d) => {
      const created = d as DemandeExamen | undefined;
      if (created?.reference) { this.toast.success(`Demande ${created.reference} envoyée.`); }
      this.load();
    });
  }

  stepIndex(d: DemandeExamen): number {
    return { soumise: 0, en_attente: 1, en_cours_traitement: 2, acceptee: 3, refusee: 3 }[d.statut];
  }
  stepLabel(s: string, d: DemandeExamen): string {
    if (s === 'decision') return d.statut === 'acceptee' ? 'Acceptée' : d.statut === 'refusee' ? 'Refusée' : 'Décision';
    return ({ soumise: 'Soumise', en_attente: 'En attente', en_cours_traitement: 'En traitement' } as Record<string, string>)[s];
  }
  tone(s: string): string {
    return ({ soumise: 'royal', en_attente: 'warning', en_cours_traitement: 'violet', acceptee: 'success', refusee: 'error' } as Record<string, string>)[s] ?? '';
  }
}

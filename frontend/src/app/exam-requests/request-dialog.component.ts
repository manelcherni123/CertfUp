import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { RouterLink } from '@angular/router';

import { DemandeExamen, Eligibilite } from '../core/models/models';
import { ExamRequestsService } from '../core/services/api.services';
import { apiError, isoDate } from '../core/utils/format';
import { CertVisualComponent } from '../shared/components/cert-visual.component';
import { AmountPipe, FrDatePipe, MinutesPipe, NrPipe, PctPipe, YesNoPipe } from '../shared/pipes/format.pipes';

/** US16 — sélection, formulaire, récapitulatif et confirmation avant soumission. */
@Component({
  selector: 'app-request-dialog',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [FormsModule, RouterLink, MatDialogModule, MatButtonModule, MatFormFieldModule, MatInputModule, CertVisualComponent, NrPipe, MinutesPipe, AmountPipe, YesNoPipe, FrDatePipe, PctPipe],
  template: `
    <div class="dlg">
      <header class="dlg-head"><span class="dlg-icon"><span class="material-symbols-rounded">outgoing_mail</span></span>
        <div><h2>{{ step() === 'done' ? 'Demande envoyée' : "Demande de passage d'examen" }}</h2>
          <p>{{ step() === 'form' ? 'Choisissez une certification en cours et précisez votre demande.' : step() === 'confirm' ? 'Vérifiez votre demande avant de la soumettre.' : 'Elle apparaît dans « Mes demandes d’examen ».' }}</p></div></header>
      <div class="dlg-body">
        @if (loading()) { <div class="skeleton" style="height: 120px"></div> }
        @else if (!eligible().length && step() === 'form') {
          <div class="callout info"><span class="material-symbols-rounded">info</span>
            <div>Aucune certification éligible : une demande est possible pour une certification <strong>en cours</strong> de votre parcours, sans autre demande déjà ouverte.
              <a routerLink="/parcours" mat-dialog-close>Voir mon parcours</a></div></div>
        } @else if (step() === 'form') {
          <div class="choices" role="radiogroup" aria-label="Certification">
            @for (e of eligible(); track e.parcours_id) {
              <button type="button" role="radio" class="choice" [class.on]="selectedId() === e.certification.id" [attr.aria-checked]="selectedId() === e.certification.id" (click)="selectedId.set(e.certification.id)">
                <app-cert-visual size="mini" [domain]="e.certification.domaine" [provider]="e.certification.fournisseur" [code]="e.certification.code" />
                <span class="grow"><strong>{{ e.certification.nom }}</strong><span class="subtle">{{ e.certification.fournisseur }}, code {{ e.certification.code_examen | nr }}</span></span>
                <span class="material-symbols-rounded">{{ selectedId() === e.certification.id ? 'radio_button_checked' : 'radio_button_unchecked' }}</span>
              </button>
            }
          </div>
          @if (touched() && !selected()) { <p class="err">Sélectionnez une certification.</p> }
          @if (selected(); as s) {
            <dl class="facts">
              <div><dt>Code d'examen</dt><dd>{{ s.certification.code_examen | nr }}</dd></div>
              <div><dt>Durée</dt><dd>{{ s.certification.duree_examen_minutes ? (s.certification.duree_examen_minutes | minutes) : 'Non renseigné' }}</dd></div>
              <div><dt>Valeur indicative</dt><dd>{{ s.certification.valeur_indicative | amount: s.certification.devise }}</dd></div>
              <div><dt>Incluse dans les frais TEK-UP</dt><dd>{{ s.certification.incluse_frais_tekup | yesNo }}</dd></div>
              <div><dt>Meilleur examen blanc</dt><dd>{{ s.meilleur_examen_blanc ? (s.meilleur_examen_blanc.pourcentage | pct) + ' %' : 'Aucun' }}</dd></div>
            </dl>
            <a class="small" [routerLink]="['/certifications', s.certification.id]" mat-dialog-close>Consulter la fiche détaillée</a>
          }
          <div class="fields">
            <mat-form-field><mat-label>Date souhaitée (facultatif)</mat-label>
              <input matInput type="date" [(ngModel)]="date" [min]="minDate" />
              @if (date && date < minDate) { <mat-error>La date doit être postérieure à aujourd'hui.</mat-error> }
              <mat-hint>Indicative : la date définitive est fixée par l'administration.</mat-hint></mat-form-field>
            <mat-form-field><mat-label>Informations complémentaires (facultatif)</mat-label>
              <textarea matInput rows="3" maxlength="2000" [(ngModel)]="infos" placeholder="Langue souhaitée, contraintes de calendrier…"></textarea>
              <mat-hint align="end">{{ infos.length }} / 2000</mat-hint></mat-form-field>
          </div>
        } @else if (step() === 'confirm') {
          <div class="recap">
            <div><span class="subtle">Certification</span><strong>{{ selected()?.certification?.nom }}</strong></div>
            <div><span class="subtle">Code</span><strong>{{ selected()?.certification?.code_examen || selected()?.certification?.code }}</strong></div>
            <div><span class="subtle">Date souhaitée</span><strong>{{ date ? (date | frDate) : 'Non précisée' }}</strong></div>
            <div><span class="subtle">Informations</span><strong>{{ infos || 'Aucune' }}</strong></div>
          </div>
          <p class="subtle">Le statut initial sera « Soumise ». Son traitement par l'administration sera visible dans vos demandes.</p>
        } @else if (created(); as d) {
          <div class="done"><span class="material-symbols-rounded icon-fill">mark_email_read</span>
            <p>Référence de votre demande</p><strong class="ref">{{ d.reference }}</strong>
            <span class="badge royal">{{ d.statut_label }}</span></div>
        }
        @if (error()) { <div class="dlg-error" role="alert"><span class="material-symbols-rounded">error</span>{{ error() }}</div> }
      </div>
      <footer class="dlg-foot">
        @switch (step()) {
          @case ('form') { <button mat-button type="button" mat-dialog-close>Annuler</button>
            <button mat-flat-button type="button" (click)="next()" [disabled]="!eligible().length">Continuer</button> }
          @case ('confirm') { <button mat-button type="button" (click)="step.set('form')" [disabled]="saving()">Modifier</button>
            <button mat-flat-button type="button" (click)="submit()" [disabled]="saving()">@if (saving()) {<span class="btn-spinner"></span>}Confirmer et envoyer</button> }
          @default { <button mat-flat-button type="button" (click)="ref.close(created())">Fermer</button> }
        }
      </footer>
    </div>
  `,
  styles: `
    .choices { display: grid; gap: 8px; }
    .choice { display: flex; gap: 12px; align-items: center; padding: 10px; border-radius: var(--r-md); border: 1.5px solid var(--border-strong); background: var(--surface);
      cursor: pointer; font: inherit; color: inherit; text-align: left; transition: border-color var(--dur), background var(--dur);
      strong { display: block; color: var(--text-title); } .subtle { display: block; } > .material-symbols-rounded { color: var(--c-royal); }
      &.on { border-color: var(--c-royal); background: var(--c-royal-soft); } }
    .facts { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin: 12px 0 6px;
      div { padding: 8px 10px; border-radius: var(--r-sm); background: var(--surface-2); } dt { font-size: 11px; color: var(--text-subtle); } dd { margin: 0; font-weight: 600; font-size: var(--fs-sm); } }
    .fields { display: grid; gap: 10px; margin-top: 14px; }
    .recap { display: grid; gap: 10px; div { display: grid; padding: 10px 12px; border-radius: var(--r-sm); background: var(--surface-2); } }
    .done { display: grid; justify-items: center; gap: 6px; text-align: center; padding: 12px 0; animation: appear 360ms var(--ease) both;
      > .material-symbols-rounded { font-size: 52px; color: var(--c-success); } }
    .ref { font-family: var(--font-display); font-size: var(--fs-2xl); color: var(--text-title); letter-spacing: .02em; }
    .err { color: var(--c-error); font-size: var(--fs-sm); }
    @media (max-width: 560px) { .facts { grid-template-columns: 1fr 1fr; } }
  `,
})
export class RequestDialogComponent {
  readonly ref = inject(MatDialogRef<RequestDialogComponent>);
  private service = inject(ExamRequestsService);
  readonly eligible = signal<Eligibilite[]>([]);
  readonly loading = signal(true);
  readonly selectedId = signal<number | null>(null);
  readonly selected = computed(() => this.eligible().find((e) => e.certification.id === this.selectedId()) ?? null);
  readonly step = signal<'form' | 'confirm' | 'done'>('form');
  readonly saving = signal(false);
  readonly error = signal('');
  readonly touched = signal(false);
  readonly created = signal<DemandeExamen | null>(null);
  readonly minDate = (() => { const d = new Date(); d.setDate(d.getDate() + 1); return isoDate(d); })();
  date = '';
  infos = '';

  constructor() {
    this.service.eligibility().subscribe({
      next: (l) => { this.eligible.set(l); if (l.length === 1) this.selectedId.set(l[0].certification.id); this.loading.set(false); },
      error: (e) => { this.error.set(apiError(e)); this.loading.set(false); },
    });
  }

  next(): void {
    this.touched.set(true);
    this.error.set('');
    if (!this.selected() || (this.date && this.date < this.minDate)) return;
    this.step.set('confirm');
  }

  submit(): void {
    const s = this.selected();
    if (!s) return;
    this.saving.set(true);
    this.service.create({ certification_id: s.certification.id, date_souhaitee: this.date || null, informations_complementaires: this.infos.trim() }).subscribe({
      next: (d) => { this.saving.set(false); this.created.set(d); this.step.set('done'); },
      error: (e) => { this.saving.set(false); this.error.set(apiError(e)); this.step.set('form'); },
    });
  }
}

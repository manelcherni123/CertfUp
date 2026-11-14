import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { Router } from '@angular/router';

import { ApiErrorBody, CertificationDetail, CommencerResponse } from '../core/models/models';
import { CatalogService, JourneyService } from '../core/services/api.services';
import { ToastService } from '../core/services/toast.service';
import { JOURS, apiError, formatMinutes, isoDate } from '../core/utils/format';
import { CertVisualComponent } from '../shared/components/cert-visual.component';
import { MinutesPipe, NrPipe } from '../shared/pipes/format.pipes';

export interface StartDialogData { certificationId: number }

const DURATIONS = [30, 45, 60, 90, 120, 150, 180, 240];

@Component({
  selector: 'app-start-certification-dialog',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [FormsModule, MatDialogModule, MatButtonModule, MatFormFieldModule, MatInputModule, MatSelectModule, CertVisualComponent, MinutesPipe, NrPipe],
  template: `
    <div class="dlg">
      <header class="dlg-head">
        <span class="dlg-icon teal"><span class="material-symbols-rounded">rocket_launch</span></span>
        <div><h2>Commencer cette certification</h2><p>Indiquez quand vous pouvez réviser : votre planning personnalisé sera généré aussitôt.</p></div>
      </header>

      <div class="dlg-body">
        @if (loadingCert()) {
          <div class="skeleton" style="height: 90px"></div>
        } @else if (cert(); as c) {
          @if (step() === 'form') {
            <section class="summary">
              <app-cert-visual size="mini" [domain]="c.domaine" [provider]="c.fournisseur" [code]="c.code" />
              <div class="grow">
                <strong>{{ c.nom }}</strong>
                <span class="subtle">{{ c.fournisseur }}, {{ c.domaine_label }}</span>
              </div>
            </section>
            <dl class="facts">
              <div><dt>Code d'examen</dt><dd>{{ c.code_examen | nr }}</dd></div>
              <div><dt>Niveau</dt><dd>{{ c.niveau_label | nr }}</dd></div>
              <div><dt>Durée d'examen</dt><dd>{{ c.duree_examen_minutes ? (c.duree_examen_minutes | minutes) : 'Non renseigné' }}</dd></div>
              <div><dt>Programme</dt><dd>{{ c.programme.length ? c.programme.length + ' modules officiels' : 'Non renseigné' }}</dd></div>
            </dl>

            @if (!c.programme.length) {
              <div class="callout warning"><span class="material-symbols-rounded">info</span>
                <div>Le programme de cette certification n'est pas encore renseigné : elle sera ajoutée à votre parcours avec vos disponibilités,
                  mais le planning ne pourra être généré qu'une fois le programme complété par l'administration.</div></div>
            }

            <fieldset>
              <legend>Vos jours de révision</legend>
              <p class="subtle">Sélectionnez au moins un jour et la durée disponible ce jour-là.</p>
              <div class="days" role="group" aria-label="Jours de disponibilité">
                @for (j of jours; track $index) {
                  <div class="day" [class.on]="selected()[$index] !== undefined">
                    <button type="button" class="day__toggle" (click)="toggleDay($index)" [attr.aria-pressed]="selected()[$index] !== undefined">
                      <span class="material-symbols-rounded">{{ selected()[$index] !== undefined ? 'check_circle' : 'radio_button_unchecked' }}</span>{{ j }}
                    </button>
                    @if (selected()[$index] !== undefined) {
                      <select class="day__dur" [ngModel]="selected()[$index]" (ngModelChange)="setDuration($index, +$event)" [attr.aria-label]="'Durée disponible le ' + j">
                        @for (d of durations; track d) { <option [value]="d">{{ fmt(d) }}</option> }
                      </select>
                    }
                  </div>
                }
              </div>
              @if (touched() && !dayCount()) { <p class="err" role="alert">Sélectionnez au moins un jour de révision.</p> }
              <p class="subtle total">Total disponible : <strong>{{ weekly() | minutes }}</strong> par semaine</p>
            </fieldset>

            <div class="grid2">
              <mat-form-field><mat-label>Durée d'une séance</mat-label>
                <mat-select [(ngModel)]="session"><mat-option [value]="45">45 min</mat-option><mat-option [value]="60">1 h</mat-option>
                  <mat-option [value]="90">1 h 30</mat-option><mat-option [value]="120">2 h</mat-option></mat-select>
                <mat-hint>Une journée longue est découpée en plusieurs séances.</mat-hint></mat-form-field>
              <mat-form-field><mat-label>Date de début</mat-label>
                <input matInput type="date" [(ngModel)]="dateDebut" [min]="today" required />
                @if (dateDebut < today) { <mat-error>La date ne peut pas être passée.</mat-error> }</mat-form-field>
              @if (needsVolume()) {
                <mat-form-field floatLabel="always"><mat-label>Volume estimé (heures)</mat-label>
                  <input matInput type="number" min="1" max="1000" [(ngModel)]="volume" required placeholder="Ex. : 20" />
                  <mat-hint>Votre estimation : la fiche officielle ne publie pas de durée.</mat-hint></mat-form-field>
              }
              <mat-form-field><mat-label>Date objectif (facultatif)</mat-label>
                <input matInput type="date" [(ngModel)]="dateObjectif" [min]="dateDebut" />
                <mat-hint>Un avertissement s'affiche si le planning la dépasse.</mat-hint></mat-form-field>
            </div>
            @if (touched() && needsVolume() && !validVolume()) { <p class="err" role="alert">Indiquez un volume estimé entre 1 et 1000 heures.</p> }
            @if (error()) { <div class="dlg-error" role="alert"><span class="material-symbols-rounded">error</span>{{ error() }}</div> }
          } @else {
            <div class="result" [class.warn]="!!result()?.planning_erreur">
              <span class="material-symbols-rounded icon-fill result__icon">{{ result()?.planning_erreur ? 'pending_actions' : 'event_available' }}</span>
              <h3>{{ c.nom }} est dans votre parcours.</h3>
              @if (result()?.planning_erreur; as pe) {
                <p>Vos disponibilités sont enregistrées, mais le planning n'a pas pu être généré :</p>
                <div class="callout warning"><span class="material-symbols-rounded">info</span>{{ pe.detail }}</div>
                <p class="subtle">Vous pourrez réessayer depuis « Mon planning » dès que l'information manquante sera disponible.</p>
              } @else {
                <p>Votre planning de révision personnalisé est prêt.</p>
              }
            </div>
          }
        }
      </div>

      <footer class="dlg-foot">
        @if (step() === 'form') {
          <button mat-button type="button" mat-dialog-close [disabled]="saving()">Annuler</button>
          <button mat-flat-button type="button" class="btn-teal" (click)="submit()" [disabled]="saving() || loadingCert()">
            @if (saving()) { <span class="btn-spinner"></span>Génération du planning… } @else { Commencer et générer mon planning }
          </button>
        } @else {
          <button mat-button type="button" (click)="go('/parcours')">Voir mon parcours</button>
          <button mat-flat-button type="button" (click)="go('/planning/' + result()!.parcours.id)">Afficher mon planning</button>
        }
      </footer>
    </div>
  `,
  styles: `
    :host { display: block; }
    .summary { display: flex; gap: 12px; align-items: center; padding: 12px; border-radius: var(--r-md); background: var(--surface-2); }
    .summary strong { display: block; color: var(--text-title); }
    .facts { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin: 12px 0; }
    .facts dt { font-size: 11px; color: var(--text-subtle); } .facts dd { margin: 0; font-size: var(--fs-sm); font-weight: 600; }
    fieldset { border: 0; padding: 0; margin: var(--sp-4) 0 var(--sp-2); }
    legend { font-family: var(--font-display); font-weight: 650; color: var(--text-title); }
    .days { display: grid; grid-template-columns: repeat(7, 1fr); gap: 6px; margin-top: 10px; }
    .day { display: grid; gap: 6px; padding: 8px 6px; border-radius: var(--r-sm); border: 1px solid var(--border-strong); background: var(--surface);
      transition: border-color var(--dur), background var(--dur), transform 120ms; }
    .day.on { border-color: var(--c-teal); background: var(--c-teal-soft); }
    .day__toggle { border: 0; background: none; display: grid; justify-items: center; gap: 2px; cursor: pointer; font: inherit;
      font-size: var(--fs-xs); font-weight: 600; color: var(--text); padding: 2px; border-radius: var(--r-xs); }
    .day__toggle .material-symbols-rounded { font-size: 20px; color: var(--text-subtle); }
    .day.on .day__toggle .material-symbols-rounded { color: var(--c-teal); font-variation-settings: 'FILL' 1; }
    .day:active { transform: scale(.97); }
    .day__dur { width: 100%; font: inherit; font-size: 12px; border-radius: 6px; border: 1px solid var(--border-strong); background: var(--surface); color: var(--text); padding: 3px 2px; }
    .total { margin-top: 8px; }
    .grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: var(--sp-3); }
    .err { color: var(--c-error); font-size: var(--fs-sm); margin-top: 6px; }
    .result { display: grid; justify-items: center; text-align: center; gap: 8px; padding: var(--sp-4) 0; animation: appear 360ms var(--ease) both; }
    .result__icon { font-size: 48px; color: var(--c-success); }
    .result.warn .result__icon { color: var(--c-warning); }
    .result .callout { text-align: left; }
    @media (max-width: 600px) {
      .days { grid-template-columns: repeat(4, 1fr); } .grid2 { grid-template-columns: 1fr; } .facts { grid-template-columns: 1fr 1fr; }
    }
  `,
})
export class StartCertificationDialogComponent {
  private data = inject<StartDialogData>(MAT_DIALOG_DATA);
  private ref = inject(MatDialogRef<StartCertificationDialogComponent>);
  private catalog = inject(CatalogService);
  private journey = inject(JourneyService);
  private toast = inject(ToastService);
  private router = inject(Router);

  readonly jours = JOURS;
  readonly durations = DURATIONS;
  readonly fmt = formatMinutes;
  readonly today = isoDate(new Date());
  readonly cert = signal<CertificationDetail | null>(null);
  readonly loadingCert = signal(true);
  readonly selected = signal<Record<number, number>>({});
  readonly touched = signal(false);
  readonly saving = signal(false);
  readonly error = signal('');
  readonly step = signal<'form' | 'done'>('form');
  readonly result = signal<CommencerResponse | null>(null);
  session = 60;
  dateDebut = this.today;
  dateObjectif = '';
  volume: number | null = null;

  readonly dayCount = computed(() => Object.keys(this.selected()).length);
  readonly weekly = computed(() => Object.values(this.selected()).reduce((a, b) => a + b, 0));
  readonly needsVolume = computed(() => {
    const c = this.cert();
    if (!c || !c.programme.length || c.duree_preparation_heures) return false;
    return !c.programme.every((m) => m.duree_estimee_minutes || (m.chapitres.length && m.chapitres.every((ch) => ch.duree_estimee_minutes)));
  });
  validVolume = () => !!this.volume && this.volume >= 1 && this.volume <= 1000;

  constructor() {
    this.catalog.detail(this.data.certificationId).subscribe({
      next: (c) => { this.cert.set(c); this.loadingCert.set(false); },
      error: (e) => { this.error.set(apiError(e)); this.loadingCert.set(false); },
    });
  }

  toggleDay(i: number): void {
    this.selected.update((s) => {
      const next = { ...s };
      if (next[i] !== undefined) delete next[i]; else next[i] = 60;
      return next;
    });
  }
  setDuration(i: number, minutes: number): void { this.selected.update((s) => ({ ...s, [i]: minutes })); }

  submit(): void {
    this.touched.set(true);
    const c = this.cert();
    if (!c || !this.dayCount() || this.dateDebut < this.today || (this.needsVolume() && !this.validVolume())) return;
    this.saving.set(true);
    this.error.set('');
    this.journey.commencer({
      certification_id: c.id,
      disponibilites: Object.entries(this.selected()).map(([d, m]) => ({ jour_semaine: +d, duree_disponible_minutes: m })),
      date_debut: this.dateDebut,
      duree_seance_minutes: this.session,
      volume_horaire_estime: this.needsVolume() ? this.volume : null,
      date_objectif: this.dateObjectif || null,
    }).subscribe({
      next: (res) => {
        this.saving.set(false);
        this.result.set(res);
        this.step.set('done');
        if (res.planning_erreur) this.toast.warning('Certification commencée. Le planning reste à générer.');
        else this.toast.success(`« ${c.nom} » ajoutée à votre parcours, planning généré.`);
      },
      error: (err) => {
        this.saving.set(false);
        const body = (err?.error ?? {}) as ApiErrorBody;
        this.error.set(body.code === 'deja_dans_parcours' ? (body.detail as string) : apiError(err));
      },
    });
  }

  go(url: string): void {
    this.ref.close(this.result());
    this.router.navigateByUrl(url);
  }
}

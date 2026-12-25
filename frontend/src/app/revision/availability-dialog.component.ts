import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatSlideToggleModule } from '@angular/material/slide-toggle';
import { switchMap, of } from 'rxjs';

import { PlanningService } from '../core/services/api.services';
import { ToastService } from '../core/services/toast.service';
import { JOURS, apiError, formatMinutes } from '../core/utils/format';

export interface AvailabilityDialogData { parcoursId: number; certificationName: string }

/** US10 — modifier ses disponibilités, puis adapter le planning (US12). */
@Component({
  selector: 'app-availability-dialog',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [FormsModule, MatDialogModule, MatButtonModule, MatFormFieldModule, MatInputModule, MatSelectModule, MatSlideToggleModule],
  template: `
    <div class="dlg">
      <header class="dlg-head"><span class="dlg-icon teal"><span class="material-symbols-rounded">event_available</span></span>
        <div><h2>Mes disponibilités</h2><p>{{ data.certificationName }}</p></div></header>
      <div class="dlg-body">
        @if (loading()) { <div class="skeleton" style="height: 140px"></div> }
        @else {
          <div class="days" role="group" aria-label="Jours de disponibilité">
            @for (j of jours; track $index) {
              <div class="day" [class.on]="selected()[$index] !== undefined">
                <button type="button" class="day__toggle" (click)="toggle($index)" [attr.aria-pressed]="selected()[$index] !== undefined">
                  <span class="material-symbols-rounded">{{ selected()[$index] !== undefined ? 'check_circle' : 'radio_button_unchecked' }}</span>{{ j }}</button>
                @if (selected()[$index] !== undefined) {
                  <select class="day__dur" [ngModel]="selected()[$index]" (ngModelChange)="set($index, +$event)" [attr.aria-label]="'Durée le ' + j">
                    @for (d of durations; track d) { <option [value]="d">{{ fmt(d) }}</option> }</select>
                }
              </div>
            }
          </div>
          @if (touched() && !count()) { <p class="err" role="alert">Sélectionnez au moins un jour.</p> }
          <p class="subtle">Total : <strong>{{ fmt(weekly()) }}</strong> par semaine</p>
          <div class="grid2">
            <mat-form-field><mat-label>Durée d'une séance</mat-label>
              <mat-select [(ngModel)]="session"><mat-option [value]="45">45 min</mat-option><mat-option [value]="60">1 h</mat-option>
                <mat-option [value]="90">1 h 30</mat-option><mat-option [value]="120">2 h</mat-option></mat-select></mat-form-field>
            <mat-form-field floatLabel="always"><mat-label>Volume estimé (heures)</mat-label>
              <input matInput type="number" min="1" max="1000" [(ngModel)]="volume" />
              <mat-hint>Utilisé seulement si la fiche ne publie pas de durée.</mat-hint></mat-form-field>
          </div>
          @if (hasPlanning()) {
            <mat-slide-toggle [(ngModel)]="adapt" class="adapt">Adapter mon planning maintenant (les tâches terminées sont conservées)</mat-slide-toggle>
          }
          @if (error()) { <div class="dlg-error" role="alert"><span class="material-symbols-rounded">error</span>{{ error() }}</div> }
        }
      </div>
      <footer class="dlg-foot">
        <button mat-button type="button" mat-dialog-close [disabled]="saving()">Annuler</button>
        <button mat-flat-button type="button" (click)="save()" [disabled]="saving() || loading()">@if (saving()) { <span class="btn-spinner"></span> }Enregistrer</button>
      </footer>
    </div>
  `,
  styles: `
    .days { display: grid; grid-template-columns: repeat(7, 1fr); gap: 6px; margin-bottom: 8px; }
    .day { display: grid; gap: 6px; padding: 8px 6px; border-radius: var(--r-sm); border: 1px solid var(--border-strong); transition: all var(--dur); }
    .day.on { border-color: var(--c-teal); background: var(--c-teal-soft); }
    .day__toggle { border: 0; background: none; display: grid; justify-items: center; gap: 2px; cursor: pointer; font: inherit; font-size: var(--fs-xs); font-weight: 600; color: var(--text); }
    .day__toggle .material-symbols-rounded { font-size: 20px; color: var(--text-subtle); }
    .day.on .day__toggle .material-symbols-rounded { color: var(--c-teal); }
    .day__dur { width: 100%; font: inherit; font-size: 12px; border-radius: 6px; border: 1px solid var(--border-strong); background: var(--surface); color: var(--text); padding: 3px 2px; }
    .grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 14px; }
    .adapt { margin-top: 12px; display: block; }
    .err { color: var(--c-error); font-size: var(--fs-sm); }
    @media (max-width: 600px) { .days { grid-template-columns: repeat(4, 1fr); } .grid2 { grid-template-columns: 1fr; } }
  `,
})
export class AvailabilityDialogComponent {
  readonly data = inject<AvailabilityDialogData>(MAT_DIALOG_DATA);
  private ref = inject(MatDialogRef<AvailabilityDialogComponent>);
  private planning = inject(PlanningService);
  private toast = inject(ToastService);
  readonly jours = JOURS;
  readonly durations = [30, 45, 60, 90, 120, 150, 180, 240];
  readonly fmt = formatMinutes;
  readonly selected = signal<Record<number, number>>({});
  readonly loading = signal(true);
  readonly saving = signal(false);
  readonly error = signal('');
  readonly touched = signal(false);
  readonly hasPlanning = signal(false);
  readonly count = computed(() => Object.keys(this.selected()).length);
  readonly weekly = computed(() => Object.values(this.selected()).reduce((a, b) => a + b, 0));
  session = 60;
  volume: number | null = null;
  adapt = true;

  constructor() {
    this.planning.availability(this.data.parcoursId).subscribe({
      next: (d) => {
        this.selected.set(Object.fromEntries(d.disponibilites.map((x) => [x.jour_semaine, x.duree_disponible_minutes])));
        this.session = d.duree_seance_minutes ?? 60;
        this.volume = d.volume_horaire_estime;
        this.hasPlanning.set(d.a_planning);
        this.loading.set(false);
      },
      error: (e) => { this.error.set(apiError(e)); this.loading.set(false); },
    });
  }

  toggle(i: number): void {
    this.selected.update((s) => { const n = { ...s }; if (n[i] !== undefined) delete n[i]; else n[i] = 60; return n; });
  }
  set(i: number, m: number): void { this.selected.update((s) => ({ ...s, [i]: m })); }

  save(): void {
    this.touched.set(true);
    if (!this.count()) return;
    if (this.volume !== null && (this.volume < 1 || this.volume > 1000)) { this.error.set('Le volume doit être compris entre 1 et 1000 heures.'); return; }
    this.saving.set(true);
    this.error.set('');
    const body = {
      disponibilites: Object.entries(this.selected()).map(([d, m]) => ({ jour_semaine: +d, duree_disponible_minutes: m })),
      duree_seance_minutes: this.session, volume_horaire_estime: this.volume,
    };
    this.planning.saveAvailability(this.data.parcoursId, body).pipe(
      switchMap(() => (this.hasPlanning() && this.adapt ? this.planning.adapt(this.data.parcoursId, true) : of(null)))
    ).subscribe({
      next: (res) => {
        this.toast.success(res ? 'Disponibilités enregistrées et planning adapté.' : 'Disponibilités enregistrées.');
        this.ref.close(true);
      },
      error: (e) => { this.saving.set(false); this.error.set(apiError(e)); },
    });
  }
}

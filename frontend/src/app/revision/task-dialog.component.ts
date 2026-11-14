import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { RouterLink } from '@angular/router';

import { StatutTache, Tache } from '../core/models/models';
import { PlanningService } from '../core/services/api.services';
import { ToastService } from '../core/services/toast.service';
import { apiError } from '../core/utils/format';
import { FrDatePipe, MinutesPipe } from '../shared/pipes/format.pipes';

@Component({
  selector: 'app-task-dialog',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [MatDialogModule, MatButtonModule, RouterLink, FrDatePipe, MinutesPipe],
  template: `
    <div class="dlg">
      <header class="dlg-head">
        <span class="dlg-icon" [class]="t().type_tache === 'examen_blanc' ? 'violet' : t().type_tache === 'revision' ? 'teal' : 'royal'">
          <span class="material-symbols-rounded">{{ t().type_tache === 'examen_blanc' ? 'quiz' : t().type_tache === 'revision' ? 'replay' : 'menu_book' }}</span></span>
        <div><h2>{{ t().titre }}</h2><p>{{ t().certification.nom }}</p></div>
      </header>
      <div class="dlg-body">
        <dl class="facts">
          <div><dt>Date prévue</dt><dd>{{ t().date_prevue | frDate: 'day' }}</dd></div>
          <div><dt>Durée estimée</dt><dd>{{ t().duree_estimee | minutes }}</dd></div>
          <div><dt>Type</dt><dd>{{ t().type_label }}</dd></div>
          <div><dt>Statut</dt><dd><span class="badge" [class]="badge()">{{ t().statut_label }}</span></dd></div>
          <div><dt>Module</dt><dd>{{ t().module_titre || 'Non renseigné' }}</dd></div>
          <div><dt>Chapitre</dt><dd>{{ t().chapitre_titre || 'Non renseigné' }}</dd></div>
          @if (t().date_realisation) { <div><dt>Réalisée le</dt><dd>{{ t().date_realisation | frDate: 'time' }}</dd></div> }
        </dl>
        @if (t().description) { <p class="desc">{{ t().description }}</p> }
        @if (t().reportee_de) { <p class="subtle"><span class="material-symbols-rounded inl">history</span>Tâche reprogrammée lors d'une adaptation du planning.</p> }
        @if (error()) { <div class="dlg-error" role="alert"><span class="material-symbols-rounded">error</span>{{ error() }}</div> }
      </div>
      <footer class="dlg-foot">
        @if (t().examen_id && t().statut !== 'terminee') { <a mat-button routerLink="/examens" mat-dialog-close>Passer l'examen blanc</a> }
        @if (t().statut === 'a_faire') { <button mat-stroked-button type="button" (click)="set('en_cours')" [disabled]="busy()">Marquer en cours</button> }
        @if (t().statut !== 'terminee') {
          <button mat-flat-button type="button" class="btn-success" (click)="set('terminee')" [disabled]="busy()">@if (busy()) {<span class="btn-spinner"></span>}Marquer comme terminée</button>
        } @else {
          <button mat-stroked-button type="button" (click)="set('a_faire')" [disabled]="busy()">Rouvrir la tâche</button>
        }
      </footer>
    </div>
  `,
  styles: `
    .facts { display: grid; grid-template-columns: 1fr 1fr; gap: 10px 16px; margin: 0 0 12px; }
    .facts dt { font-size: 11px; color: var(--text-subtle); } .facts dd { margin: 0; font-weight: 600; font-size: var(--fs-sm); }
    .facts dd::first-letter { text-transform: uppercase; }
    .desc { font-size: var(--fs-sm); line-height: 1.6; padding: 12px; border-radius: var(--r-sm); background: var(--surface-2); }
    .inl { font-size: 16px; vertical-align: -3px; margin-right: 4px; }
  `,
})
export class TaskDialogComponent {
  private ref = inject(MatDialogRef<TaskDialogComponent>);
  private planning = inject(PlanningService);
  private toast = inject(ToastService);
  readonly t = signal(inject<Tache>(MAT_DIALOG_DATA));
  readonly busy = signal(false);
  readonly error = signal('');
  readonly badge = () => ({ terminee: 'success', en_retard: 'warning', en_cours: 'royal', a_faire: '' } as Record<string, string>)[this.t().statut_affiche];

  set(statut: StatutTache): void {
    this.busy.set(true);
    this.planning.setTask(this.t().id, statut).subscribe({
      next: (res) => {
        this.toast.success(statut === 'terminee' ? 'Tâche terminée, bravo !' : 'Statut de la tâche mis à jour.');
        this.ref.close(res);
      },
      error: (e) => { this.busy.set(false); this.error.set(apiError(e)); },
    });
  }
}

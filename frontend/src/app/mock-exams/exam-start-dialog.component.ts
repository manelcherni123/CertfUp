import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatCheckboxModule } from '@angular/material/checkbox';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';

import { ExamenEtudiant } from '../core/models/models';
import { ExamsService } from '../core/services/api.services';
import { apiError } from '../core/utils/format';

/** Before the exam: key information, instructions and explicit confirmation. */
@Component({
  selector: 'app-exam-start-dialog',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [FormsModule, MatDialogModule, MatButtonModule, MatCheckboxModule],
  template: `
    <div class="dlg">
      <header class="dlg-head"><span class="dlg-icon violet"><span class="material-symbols-rounded">timer</span></span>
        <div><h2>{{ e.titre }}</h2><p>{{ e.certification.nom }}</p></div></header>
      <div class="dlg-body">
        <div class="facts">
          <div><strong>{{ e.nb_questions }}</strong><span>questions</span></div>
          <div><strong>{{ e.duree_minutes }} min</strong><span>durée</span></div>
          <div><strong>{{ e.note_reussite }} %</strong><span>pour réussir</span></div>
        </div>
        <h4>Consignes</h4>
        <p class="rules">{{ e.consignes || 'Répondez à toutes les questions avant la fin du temps imparti.' }}</p>
        <ul class="list">
          <li>Le chronomètre démarre dès que vous confirmez et continue même si vous quittez la page.</li>
          <li>À la fin du temps, vos réponses enregistrées sont corrigées automatiquement.</li>
        </ul>
        <mat-checkbox [(ngModel)]="ready">Je suis prêt(e) à commencer</mat-checkbox>
        @if (error()) { <div class="dlg-error" role="alert"><span class="material-symbols-rounded">error</span>{{ error() }}</div> }
      </div>
      <footer class="dlg-foot">
        <button mat-button type="button" mat-dialog-close [disabled]="loading()">Annuler</button>
        <button mat-flat-button type="button" (click)="start()" [disabled]="!ready || loading()">@if (loading()) {<span class="btn-spinner"></span>}Démarrer l'examen</button>
      </footer>
    </div>
  `,
  styles: `
    .facts { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-bottom: 16px;
      div { display: grid; padding: 12px; border-radius: var(--r-sm); background: var(--surface-2); text-align: center; }
      strong { font-family: var(--font-display); font-size: var(--fs-xl); color: var(--text-title); } span { font-size: var(--fs-xs); color: var(--text-muted); } }
    h4 { margin-bottom: 6px; } .rules { font-size: var(--fs-sm); color: var(--text-muted); }
    .list { font-size: var(--fs-sm); padding-left: 18px; margin: 10px 0 12px; display: grid; gap: 4px; }
  `,
})
export class ExamStartDialogComponent {
  readonly e = inject<ExamenEtudiant>(MAT_DIALOG_DATA);
  private ref = inject(MatDialogRef<ExamStartDialogComponent>);
  private service = inject(ExamsService);
  readonly loading = signal(false);
  readonly error = signal('');
  ready = false;

  start(): void {
    this.loading.set(true);
    this.service.start(this.e.id).subscribe({
      next: (a) => this.ref.close(a),
      error: (err) => { this.loading.set(false); this.error.set(apiError(err)); },
    });
  }
}

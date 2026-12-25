import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatSlideToggleModule } from '@angular/material/slide-toggle';
import { MatTooltipModule } from '@angular/material/tooltip';
import { RouterLink } from '@angular/router';

import { AdminExamSummary } from '../core/models/models';
import { AdminExamsService } from '../core/services/api.services';
import { DialogService } from '../core/services/dialog.service';
import { ToastService } from '../core/services/toast.service';
import { apiError } from '../core/utils/format';
import { EmptyStateComponent } from '../shared/components/empty-state.component';
import { FrDatePipe } from '../shared/pipes/format.pipes';

@Component({
  selector: 'app-exams-admin',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [FormsModule, RouterLink, MatButtonModule, MatSlideToggleModule, MatTooltipModule, EmptyStateComponent, FrDatePipe],
  template: `
    <div class="page">
      <header class="page-head">
        <div class="page-head__text"><h1>Gestion des examens blancs</h1>
          <p class="page-head__lead">Créez des examens blancs rattachés aux certifications. Seuls les examens publiés sont proposés aux étudiants ayant commencé la certification.</p></div>
        <div class="page-head__actions"><a mat-flat-button routerLink="/admin/examens-blancs/nouveau"><span class="material-symbols-rounded">add</span>Créer un examen blanc</a></div>
      </header>
      <div class="search"><span class="material-symbols-rounded">search</span><label for="es" class="sr-only">Rechercher</label>
        <input id="es" [ngModel]="q()" (ngModelChange)="q.set($event)" placeholder="Titre ou certification" /></div>

      @if (loading()) { <div class="skeleton" style="height: 220px"></div> }
      @else if (error()) { <app-empty-state illustration="error" title="Chargement impossible" [text]="error()"><button mat-flat-button type="button" (click)="load()">Réessayer</button></app-empty-state> }
      @else if (!items().length) {
        <app-empty-state illustration="exams" title="Aucun examen blanc" text="Créez un premier examen blanc pour une certification du catalogue.">
          <a mat-flat-button routerLink="/admin/examens-blancs/nouveau">Créer un examen blanc</a></app-empty-state>
      } @else {
        <div class="table-wrap"><table class="cu-table">
          <thead><tr><th>Examen</th><th>Certification</th><th>Questions</th><th>Durée</th><th>Réussite</th><th>Tentatives</th><th>Publié</th><th><span class="sr-only">Actions</span></th></tr></thead>
          <tbody>@for (e of filtered(); track e.id) {
            <tr>
              <td><a [routerLink]="['/admin/examens-blancs', e.id]"><strong>{{ e.titre }}</strong></a><br /><span class="subtle">Modifié le {{ e.updated_at | frDate: 'short' }}</span></td>
              <td>{{ e.certification.nom }}<br /><span class="subtle">{{ e.certification.code }}</span></td>
              <td>{{ e.nb_questions }}</td><td>{{ e.duree_minutes }} min</td><td>{{ e.note_reussite }} %</td><td>{{ e.nb_tentatives }}</td>
              <td><mat-slide-toggle [checked]="e.est_publie" (change)="publish(e, $event.checked)" [attr.aria-label]="'Publier ' + e.titre" /></td>
              <td class="actions">
                <a mat-icon-button [routerLink]="['/admin/examens-blancs', e.id]" matTooltip="Modifier" aria-label="Modifier"><span class="material-symbols-rounded">edit</span></a>
                <button mat-icon-button type="button" (click)="remove(e)" matTooltip="Supprimer" aria-label="Supprimer"><span class="material-symbols-rounded">delete</span></button>
              </td>
            </tr>
          }</tbody></table></div>
      }
    </div>
  `,
  styles: `
    .page-head__actions .material-symbols-rounded { font-size: 19px; margin-right: 4px; }
    .search { display: flex; align-items: center; gap: 8px; height: 48px; padding: 0 14px; border: 1px solid var(--border-strong); border-radius: var(--r-sm); background: var(--surface);
      color: var(--text-subtle); margin-bottom: var(--sp-4); max-width: 480px; input { border: 0; outline: 0; background: none; font: inherit; color: var(--text); width: 100%; } }
    .actions { white-space: nowrap; text-align: right; } td a { text-decoration: none; }
  `,
})
export class ExamsAdminComponent {
  private service = inject(AdminExamsService);
  private dialog = inject(DialogService);
  private toast = inject(ToastService);
  readonly items = signal<AdminExamSummary[]>([]);
  readonly loading = signal(true);
  readonly error = signal('');
  readonly q = signal('');
  readonly filtered = computed(() => {
    const t = this.q().trim().toLowerCase();
    return this.items().filter((e) => !t || `${e.titre} ${e.certification.nom} ${e.certification.code}`.toLowerCase().includes(t));
  });

  constructor() { this.load(); }

  load(): void {
    this.loading.set(true);
    this.service.list().subscribe({
      next: (r) => { this.items.set(r.results); this.loading.set(false); },
      error: (e) => { this.error.set(apiError(e)); this.loading.set(false); },
    });
  }

  publish(e: AdminExamSummary, value: boolean): void {
    this.service.publish(e.id, value).subscribe({
      next: () => { this.toast.success(value ? 'Examen publié : visible par les étudiants concernés.' : 'Examen retiré de la publication.'); this.load(); },
      error: (err) => { this.toast.error(apiError(err)); this.load(); },
    });
  }

  remove(e: AdminExamSummary): void {
    this.dialog.confirm({
      title: 'Supprimer cet examen blanc ?', message: `« ${e.titre} » et ses ${e.nb_questions} questions seront supprimés.`,
      details: e.nb_tentatives ? [`${e.nb_tentatives} tentative(s) d'étudiants seront également supprimées. Préférez la dépublication pour les conserver.`] : undefined,
      icon: 'delete', tone: 'danger', confirmLabel: 'Supprimer', action: () => this.service.remove(e.id),
    }).subscribe((ok) => { if (ok) { this.toast.success('Examen blanc supprimé.'); this.load(); } });
  }
}

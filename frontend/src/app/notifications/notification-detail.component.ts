import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { Router } from '@angular/router';

import { Notification, TypeNotification } from '../core/models/models';
import { FrDatePipe } from '../shared/pipes/format.pipes';

export const NOTIFICATION_ICONS: Record<TypeNotification, string> = {
  demande_acceptee: 'check_circle',
  demande_refusee: 'cancel',
  demande_statut: 'fact_check',
  commentaire_admin: 'forum',
  nouvelle_demande_examen: 'outgoing_mail',
  nouveau_resultat: 'verified_user',
  resultat_valide: 'verified',
  resultat_refuse: 'cancel',
  autre: 'notifications',
};

export const NOTIFICATION_TONES: Record<TypeNotification, string> = {
  demande_acceptee: 'success',
  demande_refusee: 'danger',
  demande_statut: 'royal',
  commentaire_admin: 'violet',
  nouvelle_demande_examen: 'warning',
  nouveau_resultat: 'violet',
  resultat_valide: 'success',
  resultat_refuse: 'danger',
  autre: 'teal',
};

@Component({
  selector: 'app-notification-detail',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [MatDialogModule, MatButtonModule, FrDatePipe],
  template: `
    <div class="dlg">
      <header class="dlg-head">
        <span class="dlg-icon" [class]="tones[data.type] || 'royal'">
          <span class="material-symbols-rounded">{{ icons[data.type] || 'notifications' }}</span>
        </span>
        <div><h2 mat-dialog-title class="sr-title">{{ data.titre }}</h2>
          <p>{{ data.type_label }} · {{ data.date_creation | frDate: 'time' }}</p></div>
      </header>
      <div class="dlg-body">
        <p class="msg">{{ data.message }}</p>
        <div class="meta">
          @if (data.student_name) { <span class="badge outline">{{ data.student_name }}</span> }
          @if (data.certification_nom) { <span class="badge royal">{{ data.certification_nom }}</span> }
          @if (data.demande_reference) { <span class="badge outline">{{ data.demande_reference }}</span> }
          @if (data.demande_statut) { <span class="badge">{{ data.demande_statut }}</span> }
          @if (data.resultat_reference) { <span class="badge outline">{{ data.resultat_reference }}</span> }
          @if (data.resultat_statut) { <span class="badge">{{ data.resultat_statut }}</span> }
        </div>
      </div>
      <footer class="dlg-foot">
        <button mat-button type="button" (click)="ref.close()">Fermer</button>
        @if (data.action_url) {
          <button mat-flat-button type="button" (click)="openRelated()">
            <span class="material-symbols-rounded">open_in_new</span>{{ actionLabel() }}
          </button>
        }
      </footer>
    </div>
  `,
  styles: `
    .sr-title { padding: 0 !important; margin: 0 !important; font-size: var(--fs-xl) !important; }
    .sr-title::before { display: none !important; }
    .msg { white-space: pre-line; line-height: 1.6; color: var(--text); }
    .meta { display: flex; flex-wrap: wrap; gap: 6px; margin-top: var(--sp-3); }
    :host { display: block; max-width: 520px; }
  `,
})
export class NotificationDetailComponent {
  readonly data = inject<Notification>(MAT_DIALOG_DATA);
  readonly ref = inject(MatDialogRef<NotificationDetailComponent>);
  private router = inject(Router);
  readonly icons = NOTIFICATION_ICONS;
  readonly tones = NOTIFICATION_TONES;

  actionLabel(): string {
    if (this.data.audience === 'admin') {
      return this.data.type === 'nouveau_resultat' ? 'Voir le résultat' : 'Voir la demande';
    }
    return this.data.resultat_id ? 'Voir mes résultats' : 'Voir ma demande';
  }

  openRelated(): void {
    this.ref.close();
    if (this.data.action_url) this.router.navigateByUrl(this.data.action_url);
  }
}

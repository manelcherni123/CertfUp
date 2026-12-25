import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { Observable } from 'rxjs';

import { apiError } from '../../core/utils/format';

export interface ConfirmData {
  title: string;
  message: string;
  icon?: string;
  tone?: 'royal' | 'danger' | 'warning' | 'teal' | 'success' | 'violet';
  confirmLabel?: string;
  cancelLabel?: string;
  details?: string[];
  /** Optional async action run on confirm; the dialog shows loading and errors. */
  action?: () => Observable<unknown>;
}

/** Generic confirmation dialog (replaces confirm()). Closes with the action result or true. */
@Component({
  selector: 'app-confirm-dialog',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [MatDialogModule, MatButtonModule],
  template: `
    <div class="dlg">
      <header class="dlg-head">
        <span class="dlg-icon" [class]="data.tone ?? 'royal'"><span class="material-symbols-rounded">{{ data.icon ?? 'help' }}</span></span>
        <div><h2 mat-dialog-title class="sr-title">{{ data.title }}</h2><p>{{ data.message }}</p></div>
      </header>
      @if (data.details?.length || error()) {
        <div class="dlg-body">
          @if (data.details?.length) { <ul class="details">@for (d of data.details; track d) {<li>{{ d }}</li>}</ul> }
          @if (error()) { <div class="dlg-error" role="alert"><span class="material-symbols-rounded">error</span>{{ error() }}</div> }
        </div>
      }
      <footer class="dlg-foot">
        <button mat-button type="button" (click)="ref.close(false)" [disabled]="loading()">{{ data.cancelLabel ?? 'Annuler' }}</button>
        <button mat-flat-button type="button" cdkFocusInitial [class.btn-danger]="data.tone === 'danger'" (click)="confirm()" [disabled]="loading()">
          @if (loading()) { <span class="btn-spinner"></span> }{{ data.confirmLabel ?? 'Confirmer' }}
        </button>
      </footer>
    </div>
  `,
  styles: `
    .sr-title { padding: 0 !important; margin: 0 !important; font-size: var(--fs-xl) !important; }
    .sr-title::before { display: none !important; }
    .details { margin: 0; padding-left: 18px; color: var(--text); font-size: var(--fs-sm); display: grid; gap: 4px; }
    :host { display: block; max-width: 480px; }
  `,
})
export class ConfirmDialogComponent {
  readonly data = inject<ConfirmData>(MAT_DIALOG_DATA);
  readonly ref = inject(MatDialogRef<ConfirmDialogComponent>);
  readonly loading = signal(false);
  readonly error = signal('');

  confirm(): void {
    if (!this.data.action) { this.ref.close(true); return; }
    this.loading.set(true);
    this.error.set('');
    this.data.action().subscribe({
      next: (result) => this.ref.close(result ?? true),
      error: (err) => { this.loading.set(false); this.error.set(apiError(err)); },
    });
  }
}

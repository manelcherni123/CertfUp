import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';

import { AuthService } from '../core/services/auth.service';
import { ToastService } from '../core/services/toast.service';
import { apiError } from '../core/utils/format';

@Component({
  selector: 'app-password-dialog',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [ReactiveFormsModule, MatDialogModule, MatButtonModule, MatFormFieldModule, MatInputModule],
  template: `
    <form class="dlg" [formGroup]="form" (ngSubmit)="submit()">
      <header class="dlg-head"><span class="dlg-icon violet"><span class="material-symbols-rounded">key</span></span>
        <div><h2>Changer de mot de passe</h2><p>Votre nouveau mot de passe doit contenir au moins 8 caractères.</p></div></header>
      <div class="dlg-body stack-sm">
        <mat-form-field><mat-label>Mot de passe actuel</mat-label><input matInput type="password" formControlName="old_password" autocomplete="current-password" /></mat-form-field>
        <mat-form-field><mat-label>Nouveau mot de passe</mat-label><input matInput type="password" formControlName="new_password" autocomplete="new-password" />
          @if (form.controls.new_password.hasError('minlength')) { <mat-error>8 caractères minimum.</mat-error> }</mat-form-field>
        <mat-form-field><mat-label>Confirmation</mat-label><input matInput type="password" formControlName="new_password_confirm" autocomplete="new-password" /></mat-form-field>
        @if (error()) { <div class="dlg-error" role="alert"><span class="material-symbols-rounded">error</span>{{ error() }}</div> }
      </div>
      <footer class="dlg-foot">
        <button mat-button type="button" mat-dialog-close [disabled]="loading()">Annuler</button>
        <button mat-flat-button type="submit" [disabled]="loading()">@if (loading()) { <span class="btn-spinner"></span> }Changer le mot de passe</button>
      </footer>
    </form>
  `,
})
export class PasswordDialogComponent {
  private fb = inject(FormBuilder);
  private auth = inject(AuthService);
  private toast = inject(ToastService);
  private ref = inject(MatDialogRef<PasswordDialogComponent>);
  readonly loading = signal(false);
  readonly error = signal('');
  readonly form = this.fb.nonNullable.group({
    old_password: ['', Validators.required],
    new_password: ['', [Validators.required, Validators.minLength(8)]],
    new_password_confirm: ['', Validators.required],
  });

  submit(): void {
    if (this.form.invalid) { this.form.markAllAsTouched(); return; }
    const v = this.form.getRawValue();
    if (v.new_password !== v.new_password_confirm) { this.error.set('Les mots de passe ne correspondent pas.'); return; }
    this.loading.set(true);
    this.error.set('');
    this.auth.changePassword(v).subscribe({
      next: () => { this.toast.success('Mot de passe modifié.'); this.ref.close(true); },
      error: (err) => { this.loading.set(false); this.error.set(apiError(err)); },
    });
  }
}

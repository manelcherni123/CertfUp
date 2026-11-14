import { Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';
import { Router, RouterLink } from '@angular/router';
import { finalize } from 'rxjs';

import { AuthService } from '../../services/auth.service';
import { FILIERES, NIVEAUX_ETUDE, DOMAINES } from '../../constants';
import { firstErrorMessage } from '../../interfaces';

@Component({
  selector: 'app-register',
  imports: [ReactiveFormsModule, RouterLink],
  styleUrl: './register.component.scss',
  templateUrl: './register.component.html',
})
export class RegisterComponent {
  readonly domaines = DOMAINES;
  readonly niveauxEtude = NIVEAUX_ETUDE;
  readonly filieres = FILIERES;

  private readonly fb = inject(FormBuilder);

  form = this.fb.group({
    email: ['', [Validators.required, Validators.email]],
    password: ['', [Validators.required, Validators.minLength(8)]],
    password_confirm: ['', Validators.required],
    first_name: ['', Validators.required],
    last_name: ['', Validators.required],
    niveau_etude: ['', Validators.required],
    filiere: ['', Validators.required],
    centres_interet: [[] as string[]],
    objectifs_carriere: [''],
  });

  readonly loading = signal(false);
  readonly error = signal('');
  readonly success = signal(false);
  readonly showPassword = signal(false);

  constructor(
    private readonly auth: AuthService,
    private readonly router: Router
  ) {}

  togglePassword(): void {
    this.showPassword.update((v) => !v);
  }

  isSelected(code: string): boolean {
    return (this.form.controls.centres_interet.value ?? []).includes(code);
  }

  get selectedCount(): number {
    return this.form.controls.centres_interet.value?.length ?? 0;
  }

  get passwordMismatch(): boolean {
    const { password, password_confirm } = this.form.controls;
    return password_confirm.touched && !!password_confirm.value && password.value !== password_confirm.value;
  }

  toggleInteret(code: string): void {
    const control = this.form.controls.centres_interet;
    const current = [...(control.value ?? [])];
    const index = current.indexOf(code);
    if (index >= 0) current.splice(index, 1);
    else if (current.length < 10) current.push(code);
    control.setValue(current);
  }

  submit(): void {
    if (this.form.invalid || this.passwordMismatch) {
      this.form.markAllAsTouched();
      return;
    }
    this.loading.set(true);
    this.error.set('');
    const value = this.form.value;
    this.auth
      .register({
        email: value.email ?? '',
        password: value.password ?? '',
        password_confirm: value.password_confirm ?? '',
        first_name: value.first_name ?? '',
        last_name: value.last_name ?? '',
        niveau_etude: value.niveau_etude ?? '',
        filiere: value.filiere ?? '',
        centres_interet: value.centres_interet ?? [],
        objectifs_carriere: value.objectifs_carriere ?? '',
      })
      .pipe(finalize(() => this.loading.set(false)))
      .subscribe({
        next: () => {
          this.success.set(true);
          this.router.navigate(['/login']);
        },
        error: (err: HttpErrorResponse) => {
          this.error.set(
            err.status === 0
              ? 'Serveur injoignable. Vérifiez votre connexion.'
              : firstErrorMessage(err, "L'inscription a échoué.")
          );
        },
      });
  }
}
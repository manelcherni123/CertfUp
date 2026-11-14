import { Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';
import { finalize } from 'rxjs';

import { AuthService } from '../../services/auth.service';
import { firstErrorMessage } from '../../interfaces';

@Component({
  selector: 'app-login',
  imports: [ReactiveFormsModule, RouterLink],
  styleUrl: './login.component.scss',
  templateUrl: './login.component.html',
})
export class LoginComponent {
  private readonly fb = inject(FormBuilder);

  form = this.fb.group({
    email: ['', [Validators.required, Validators.email]],
    password: ['', Validators.required],
  });

  readonly loading = signal(false);
  readonly error = signal('');
  readonly showPassword = signal(false);

  constructor(
    private readonly auth: AuthService,
    private readonly router: Router,
    private readonly route: ActivatedRoute
  ) {}

  togglePassword(): void {
    this.showPassword.update((v) => !v);
  }

  submit(): void {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    this.loading.set(true);
    this.error.set('');
    const { email, password } = this.form.value;
    this.auth
      .login(email ?? '', password ?? '')
      .pipe(finalize(() => this.loading.set(false)))
      .subscribe({
        next: () => {
          const returnUrl = this.route.snapshot.queryParamMap.get('returnUrl');
          const target =
            this.auth.currentUser()?.role === 'admin' ? '/admin/certifications' : '/catalog';
          this.router.navigate([returnUrl && returnUrl.startsWith('/') ? returnUrl : target]);
        },
        error: (err: HttpErrorResponse) => {
          if (err.status === 0) {
            this.error.set('Serveur injoignable. Vérifiez votre connexion.');
          } else if (err.status === 429) {
            this.error.set('Trop de tentatives. Réessayez dans une minute.');
          } else {
            this.error.set(firstErrorMessage(err, 'Identifiants incorrects. Veuillez réessayer.'));
          }
        },
      });
  }
}
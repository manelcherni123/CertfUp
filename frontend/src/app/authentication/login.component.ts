import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatTooltipModule } from '@angular/material/tooltip';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';

import { AuthService } from '../core/services/auth.service';
import { DialogService } from '../core/services/dialog.service';
import { ThemeService } from '../core/services/theme.service';
import { ToastService } from '../core/services/toast.service';
import { apiError } from '../core/utils/format';
import { CertVisualComponent } from '../shared/components/cert-visual.component';
import { IllustrationComponent } from '../shared/components/illustration.component';
import { LogoComponent } from '../shared/components/logo.component';
import { PhotoComponent } from '../shared/components/photo.component';

@Component({
  selector: 'app-login',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [ReactiveFormsModule, RouterLink, MatButtonModule, MatFormFieldModule, MatInputModule, MatTooltipModule, LogoComponent, CertVisualComponent, IllustrationComponent, PhotoComponent],
  styleUrl: './auth-layout.scss',
  template: `
    <div class="auth">
      <section class="auth__aside">
        <app-photo class="auth__scene" src="assets/img/photos/academy.jpg" scene="academy" />
        <a routerLink="/connexion" class="auth__brand" aria-label="Certi-Up"><app-logo /></a>
        <div class="auth__tiles" aria-hidden="true">
          <app-cert-visual domain="cloud" provider="Microsoft" code="AZ-900" />
          <app-cert-visual domain="reseaux" provider="Cisco" code="200-301" />
          <app-cert-visual domain="developpement" provider="Python Institute" code="PCEP-30-03" />
          <app-illustration name="login" />
        </div>
        <div class="auth__pitch">
          <h1>Votre prochaine certification commence ici.</h1>
          <p>Le catalogue TEK-UP, des recommandations adaptées à votre profil et un planning de révision qui suit votre rythme.</p>
        </div>
        <p class="auth__note"><span class="material-symbols-rounded">verified</span>Catalogue issu du site officiel tek-up.de/certif</p>
      </section>

      <section class="auth__main">
        <button type="button" class="auth__theme theme-mini" (click)="theme.toggle()"
          [matTooltip]="theme.theme() === 'dark' ? 'Passer en mode clair' : 'Passer en mode sombre'"
          [attr.aria-label]="theme.theme() === 'dark' ? 'Passer en mode clair' : 'Passer en mode sombre'">
          <span class="material-symbols-rounded icon-fill">{{ theme.theme() === 'dark' ? 'light_mode' : 'dark_mode' }}</span>
        </button>
        <div class="auth__card">
          <header class="auth__head">
            <h2>Connexion</h2>
            <p>Accédez à votre espace avec votre email TEK-UP.</p>
          </header>
          @if (expired) { <div class="callout warning"><span class="material-symbols-rounded">schedule</span>Votre session a expiré. Connectez-vous à nouveau.</div> }
          <form [formGroup]="form" (ngSubmit)="submit()" novalidate>
            <mat-form-field>
              <mat-label>Email</mat-label>
              <input matInput type="email" formControlName="email" autocomplete="email" required />
              <span matPrefix class="material-symbols-rounded pfx">mail</span>
              @if (form.controls.email.hasError('required')) { <mat-error>L'email est obligatoire.</mat-error> }
              @if (form.controls.email.hasError('email')) { <mat-error>Format d'email invalide.</mat-error> }
            </mat-form-field>
            <mat-form-field>
              <mat-label>Mot de passe</mat-label>
              <input matInput [type]="showPassword() ? 'text' : 'password'" formControlName="password" autocomplete="current-password" required />
              <span matPrefix class="material-symbols-rounded pfx">lock</span>
              <button type="button" matSuffix class="eye" (click)="showPassword.set(!showPassword())"
                [attr.aria-label]="showPassword() ? 'Masquer le mot de passe' : 'Afficher le mot de passe'" [attr.aria-pressed]="showPassword()">
                <span class="material-symbols-rounded">{{ showPassword() ? 'visibility_off' : 'visibility' }}</span>
              </button>
              @if (form.controls.password.hasError('required')) { <mat-error>Le mot de passe est obligatoire.</mat-error> }
            </mat-form-field>
            @if (error()) { <div class="dlg-error" role="alert"><span class="material-symbols-rounded">error</span>{{ error() }}</div> }
            <button mat-flat-button class="submit" type="submit" [disabled]="loading()">
              @if (loading()) { <span class="btn-spinner"></span>Connexion… } @else { Se connecter }
            </button>
          </form>
          <p class="switch">Pas encore de compte ? <a routerLink="/inscription">Créer un compte étudiant</a></p>
        </div>
      </section>
    </div>
  `,
  styles: `
    .pfx { color: var(--text-subtle); font-size: 20px; padding: 0 4px 0 12px; }
    .eye { border: 0; background: none; color: var(--text-muted); cursor: pointer; padding: 0 10px; display: grid; place-items: center; }
    .theme-mini { width: 40px; height: 40px; border-radius: 50%; border: 1px solid var(--border); background: var(--surface); color: var(--c-violet); cursor: pointer; display: grid; place-items: center; }
  `,
})
export class LoginComponent {
  private fb = inject(FormBuilder);
  private auth = inject(AuthService);
  private router = inject(Router);
  private route = inject(ActivatedRoute);
  private dialog = inject(DialogService);
  private toast = inject(ToastService);
  readonly theme = inject(ThemeService);

  readonly form = this.fb.nonNullable.group({
    email: ['', [Validators.required, Validators.email]],
    password: ['', Validators.required],
  });
  readonly loading = signal(false);
  readonly error = signal('');
  readonly showPassword = signal(false);
  readonly expired = !!this.route.snapshot.queryParamMap.get('expire');

  submit(): void {
    if (this.form.invalid) { this.form.markAllAsTouched(); return; }
    this.loading.set(true);
    this.error.set('');
    const { email, password } = this.form.getRawValue();
    this.auth.login(email.trim(), password).subscribe({
      next: (res) => {
        this.loading.set(false);
        this.toast.success(`Bonjour ${res.user?.first_name ?? ''}, vous êtes connecté.`);
        const back = this.route.snapshot.queryParamMap.get('retour');
        this.router.navigateByUrl(back && !back.startsWith('/connexion') ? back : this.auth.homeUrl());
      },
      error: (err: HttpErrorResponse) => {
        this.loading.set(false);
        const message = apiError(err, 'Connexion impossible.');
        if (err.status === 0 || err.status === 429 || err.status >= 500) {
          this.dialog.confirm({
            title: 'Connexion impossible', message, icon: err.status === 429 ? 'hourglass' : 'cloud_off',
            tone: 'danger', confirmLabel: 'Compris', cancelLabel: 'Fermer',
            details: err.status === 429 ? ['Trop de tentatives : patientez une minute avant de réessayer.'] : ['Vérifiez que le serveur Django est démarré sur le port 8000.'],
          }).subscribe();
        }
        this.error.set(message);
      },
    });
  }
}

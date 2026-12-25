import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { AbstractControl, FormBuilder, ReactiveFormsModule, ValidationErrors, Validators } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatTooltipModule } from '@angular/material/tooltip';
import { Router, RouterLink } from '@angular/router';

import { AuthService } from '../core/services/auth.service';
import { DialogService } from '../core/services/dialog.service';
import { ThemeService } from '../core/services/theme.service';
import { apiError, fieldErrors } from '../core/utils/format';
import { IllustrationComponent } from '../shared/components/illustration.component';
import { LogoComponent } from '../shared/components/logo.component';
import { PhotoComponent } from '../shared/components/photo.component';

function matchPasswords(group: AbstractControl): ValidationErrors | null {
  const p = group.get('password')?.value;
  const c = group.get('password_confirm')?.value;
  return p && c && p !== c ? { mismatch: true } : null;
}

@Component({
  selector: 'app-register',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [ReactiveFormsModule, RouterLink, MatButtonModule, MatFormFieldModule, MatInputModule, MatTooltipModule, LogoComponent, IllustrationComponent, PhotoComponent],
  styleUrl: './auth-layout.scss',
  template: `
    <div class="auth">
      <section class="auth__aside">
        <app-photo class="auth__scene" src="assets/img/photos/academy.jpg" scene="academy" />
        <a routerLink="/connexion" class="auth__brand" aria-label="Certi-Up"><app-logo /></a>
        <div class="auth__tiles" aria-hidden="true"><app-illustration name="register" class="big" /></div>
        <div class="auth__pitch">
          <h1>Montez en compétences, une certification à la fois.</h1>
          <p>Créez votre compte étudiant en une minute. Vous compléterez votre profil ensuite pour recevoir des recommandations.</p>
        </div>
        <p class="auth__note"><span class="material-symbols-rounded">shield_person</span>Inscription réservée aux étudiants : le rôle est attribué automatiquement.</p>
      </section>
      <section class="auth__main">
        <button type="button" class="auth__theme theme-mini" (click)="theme.toggle()"
          [matTooltip]="theme.theme() === 'dark' ? 'Passer en mode clair' : 'Passer en mode sombre'"
          [attr.aria-label]="theme.theme() === 'dark' ? 'Passer en mode clair' : 'Passer en mode sombre'">
          <span class="material-symbols-rounded icon-fill">{{ theme.theme() === 'dark' ? 'light_mode' : 'dark_mode' }}</span>
        </button>
        <div class="auth__card">
          <header class="auth__head"><h2>Créer un compte</h2><p>Tous les champs sont obligatoires.</p></header>
          <form [formGroup]="form" (ngSubmit)="submit()" novalidate>
            <div class="row2">
              <mat-form-field>
                <mat-label>Prénom</mat-label>
                <input matInput formControlName="first_name" autocomplete="given-name" />
                @if (form.controls.first_name.invalid) { <mat-error>Le prénom est obligatoire.</mat-error> }
              </mat-form-field>
              <mat-form-field>
                <mat-label>Nom</mat-label>
                <input matInput formControlName="last_name" autocomplete="family-name" />
                @if (form.controls.last_name.invalid) { <mat-error>Le nom est obligatoire.</mat-error> }
              </mat-form-field>
            </div>
            <mat-form-field [class.field-success]="form.controls.email.valid && form.controls.email.dirty">
              <mat-label>Email</mat-label>
              <input matInput type="email" formControlName="email" autocomplete="email" />
              @if (form.controls.email.hasError('required')) { <mat-error>L'email est obligatoire.</mat-error> }
              @if (form.controls.email.hasError('email')) { <mat-error>Format d'email invalide.</mat-error> }
              @if (form.controls.email.hasError('server')) { <mat-error>{{ form.controls.email.getError('server') }}</mat-error> }
            </mat-form-field>
            <mat-form-field>
              <mat-label>Mot de passe</mat-label>
              <input matInput [type]="show() ? 'text' : 'password'" formControlName="password" autocomplete="new-password" />
              <button type="button" matSuffix class="eye" (click)="show.set(!show())" [attr.aria-label]="show() ? 'Masquer les mots de passe' : 'Afficher les mots de passe'">
                <span class="material-symbols-rounded">{{ show() ? 'visibility_off' : 'visibility' }}</span>
              </button>
              @if (form.controls.password.hasError('required')) { <mat-error>Le mot de passe est obligatoire.</mat-error> }
              @if (form.controls.password.hasError('minlength')) { <mat-error>8 caractères minimum.</mat-error> }
              @if (form.controls.password.hasError('server')) { <mat-error>{{ form.controls.password.getError('server') }}</mat-error> }
            </mat-form-field>
            <div class="strength" aria-live="polite">
              <div class="strength__bar">@for (i of [1, 2, 3, 4]; track i) { <span [class.on]="strength() >= i" [class]="'s' + strength()"></span> }</div>
              <div class="rules">
                @for (r of rules(); track r.label) { <span [class.ok]="r.ok"><span class="material-symbols-rounded">{{ r.ok ? 'check' : 'remove' }}</span>{{ r.label }}</span> }
              </div>
              <span class="strength__label">Robustesse : {{ strengthLabel() }}</span>
            </div>
            <mat-form-field>
              <mat-label>Confirmation du mot de passe</mat-label>
              <input matInput [type]="show() ? 'text' : 'password'" formControlName="password_confirm" autocomplete="new-password" />
              @if (form.controls.password_confirm.hasError('required')) { <mat-error>Confirmez le mot de passe.</mat-error> }
            </mat-form-field>
            @if (form.hasError('mismatch') && form.controls.password_confirm.dirty) {
              <div class="dlg-error" role="alert"><span class="material-symbols-rounded">error</span>Les mots de passe ne correspondent pas.</div>
            }
            @if (error()) { <div class="dlg-error" role="alert"><span class="material-symbols-rounded">error</span>{{ error() }}</div> }
            <button mat-flat-button class="submit" type="submit" [disabled]="loading()">
              @if (loading()) { <span class="btn-spinner"></span>Création du compte… } @else { Créer mon compte }
            </button>
          </form>
          <p class="switch">Déjà inscrit ? <a routerLink="/connexion">Se connecter</a></p>
        </div>
      </section>
    </div>
  `,
  styles: `
    .eye { border: 0; background: none; color: var(--text-muted); cursor: pointer; padding: 0 10px; display: grid; place-items: center; }
    .theme-mini { width: 40px; height: 40px; border-radius: 50%; border: 1px solid var(--border); background: var(--surface); color: var(--c-violet); cursor: pointer; display: grid; place-items: center; }
    .auth__tiles .big { position: static; width: min(320px, 90%); margin: 0 auto; }
  `,
})
export class RegisterComponent {
  private fb = inject(FormBuilder);
  private auth = inject(AuthService);
  private router = inject(Router);
  private dialog = inject(DialogService);
  readonly theme = inject(ThemeService);

  readonly form = this.fb.nonNullable.group({
    first_name: ['', [Validators.required, Validators.maxLength(100)]],
    last_name: ['', [Validators.required, Validators.maxLength(100)]],
    email: ['', [Validators.required, Validators.email]],
    password: ['', [Validators.required, Validators.minLength(8)]],
    password_confirm: ['', Validators.required],
  }, { validators: matchPasswords });
  readonly loading = signal(false);
  readonly error = signal('');
  readonly show = signal(false);

  private password = toSignal(this.form.controls.password.valueChanges, { initialValue: '' });
  readonly rules = computed(() => {
    const p = this.password();
    return [
      { label: '8 caractères', ok: p.length >= 8 },
      { label: 'Une majuscule', ok: /[A-Z]/.test(p) },
      { label: 'Un chiffre', ok: /\d/.test(p) },
      { label: 'Un symbole', ok: /[^A-Za-z0-9]/.test(p) },
    ];
  });
  readonly strength = computed(() => (this.password() ? Math.max(1, this.rules().filter((r) => r.ok).length) : 0));
  readonly strengthLabel = computed(() => ['à saisir', 'faible', 'moyenne', 'bonne', 'excellente'][this.strength()]);

  submit(): void {
    if (this.form.invalid) { this.form.markAllAsTouched(); this.form.controls.password_confirm.markAsDirty(); return; }
    this.loading.set(true);
    this.error.set('');
    const v = this.form.getRawValue();
    this.auth.register({ ...v, email: v.email.trim().toLowerCase(), first_name: v.first_name.trim(), last_name: v.last_name.trim() }).subscribe({
      next: (res) => {
        this.loading.set(false);
        this.dialog.confirm({
          title: `Bienvenue ${res.user?.first_name ?? ''} !`,
          message: 'Votre compte étudiant est créé. Complétez votre profil (niveau, filière, centres d’intérêt, objectifs) pour obtenir des recommandations personnalisées.',
          icon: 'celebration', tone: 'success', confirmLabel: 'Compléter mon profil', cancelLabel: 'Plus tard',
        }).subscribe((ok) => this.router.navigate([ok ? '/profil' : '/accueil']));
      },
      error: (err) => {
        this.loading.set(false);
        const fields = fieldErrors(err);
        for (const key of ['email', 'password'] as const) {
          if (fields[key]) this.form.controls[key].setErrors({ server: fields[key] });
        }
        this.error.set(apiError(err, "L'inscription n'a pas abouti."));
      },
    });
  }
}

import { Component, computed, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';
import { finalize } from 'rxjs';

import { AuthService } from '../../services/auth.service';
import { DOMAINES, FILIERES, NIVEAUX_ETUDE } from '../../constants';
import { ProfilePayload, firstErrorMessage } from '../../interfaces';

@Component({
  selector: 'app-profile',
  imports: [ReactiveFormsModule],
  styleUrl: './profile.component.scss',
  templateUrl: './profile.component.html',
})
export class ProfileComponent {
  readonly domaines = DOMAINES;
  readonly niveauxEtude = NIVEAUX_ETUDE;
  readonly filieres = FILIERES;

  readonly isStudent = computed(() => this.auth.currentUser()?.role === 'student');

  private readonly fb = inject(FormBuilder);

  profileForm = this.fb.nonNullable.group({
    email: ['', [Validators.required, Validators.email]],
    first_name: ['', Validators.required],
    last_name: ['', Validators.required],
    niveau_etude: [''],
    filiere: [''],
    centres_interet: [[] as string[]],
    objectifs_carriere: [''],
  });

  passwordForm = this.fb.nonNullable.group({
    old_password: ['', Validators.required],
    new_password: ['', [Validators.required, Validators.minLength(8)]],
    new_password_confirm: ['', Validators.required],
  });

  readonly profileLoading = signal(false);
  readonly profileError = signal('');
  readonly profileSuccess = signal('');

  readonly passwordLoading = signal(false);
  readonly passwordError = signal('');
  readonly passwordSuccess = signal('');

  constructor(private readonly auth: AuthService) {
    const user = this.auth.currentUser();
    if (user) {
      this.profileForm.patchValue({
        email: user.email,
        first_name: user.first_name,
        last_name: user.last_name,
        niveau_etude: user.niveau_etude ?? '',
        filiere: user.filiere ?? '',
        centres_interet: [...(user.centres_interet ?? [])],
        objectifs_carriere: user.objectifs_carriere ?? '',
      });
    }
  }

  toggleInteret(code: string): void {
    const control = this.profileForm.controls.centres_interet;
    const current = [...(control.value ?? [])];
    const index = current.indexOf(code);
    if (index >= 0) current.splice(index, 1);
    else if (current.length < 10) current.push(code);
    control.setValue(current);
  }

  submitProfile(): void {
    if (this.profileForm.invalid) {
      this.profileForm.markAllAsTouched();
      return;
    }
    this.profileLoading.set(true);
    this.profileError.set('');
    this.profileSuccess.set('');
    const value = this.profileForm.getRawValue();

    const payload: ProfilePayload = {
      email: value.email,
      first_name: value.first_name,
      last_name: value.last_name,
    };
    if (this.isStudent()) {
      if (value.niveau_etude) payload.niveau_etude = value.niveau_etude;
      if (value.filiere) payload.filiere = value.filiere;
      payload.centres_interet = value.centres_interet;
      payload.objectifs_carriere = value.objectifs_carriere;
    }

    this.auth
      .updateProfile(payload)
      .pipe(finalize(() => this.profileLoading.set(false)))
      .subscribe({
        next: () => {
          this.profileSuccess.set('Votre profil a été mis à jour.');
        },
        error: (err: HttpErrorResponse) => {
          this.profileError.set(
            firstErrorMessage(err, 'La mise à jour du profil a échoué.')
          );
        },
      });
  }

  submitPassword(): void {
    if (this.passwordForm.invalid) {
      this.passwordForm.markAllAsTouched();
      return;
    }
    const value = this.passwordForm.getRawValue();
    if (value.new_password !== value.new_password_confirm) {
      this.passwordError.set('Les mots de passe ne correspondent pas.');
      return;
    }
    this.passwordLoading.set(true);
    this.passwordError.set('');
    this.passwordSuccess.set('');
    this.auth
      .changePassword({
        old_password: value.old_password,
        new_password: value.new_password,
        new_password_confirm: value.new_password_confirm,
      })
      .pipe(finalize(() => this.passwordLoading.set(false)))
      .subscribe({
        next: () => {
          this.passwordSuccess.set('Votre mot de passe a été modifié.');
          this.passwordForm.reset();
        },
        error: (err: HttpErrorResponse) => {
          this.passwordError.set(
            firstErrorMessage(err, 'Le changement de mot de passe a échoué.')
          );
        },
      });
  }
}
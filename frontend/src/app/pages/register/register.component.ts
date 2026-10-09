import { Component, inject } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';
import { Router, RouterLink } from '@angular/router';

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

  loading = false;
  error = '';
  success = false;

  constructor(
    private readonly auth: AuthService,
    private readonly router: Router
  ) {}

  toggleInteret(code: string): void {
    const control = this.form.controls.centres_interet;
    const current = [...(control.value ?? [])];
    const index = current.indexOf(code);
    if (index >= 0) current.splice(index, 1);
    else if (current.length < 10) current.push(code);
    control.setValue(current);
  }

  submit(): void {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    this.loading = true;
    this.error = '';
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
      .subscribe({
        next: () => {
          this.loading = false;
          this.success = true;
          this.router.navigate(['/login']);
        },
        error: (err: HttpErrorResponse) => {
          this.loading = false;
          this.error = firstErrorMessage(err, "L'inscription a échoué.");
        },
      });
  }
}
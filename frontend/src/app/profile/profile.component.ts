import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatTooltipModule } from '@angular/material/tooltip';

import { AuthService } from '../core/services/auth.service';
import { DialogService } from '../core/services/dialog.service';
import { ToastService } from '../core/services/toast.service';
import { DOMAINES, DOMAIN_MAP, FILIERES, NIVEAUX_ETUDE, apiError, fieldErrors, labelOf } from '../core/utils/format';
import { AVATAR_STYLES, AvatarComponent } from '../shared/components/avatar.component';
import { IllustrationComponent } from '../shared/components/illustration.component';
import { FrDatePipe } from '../shared/pipes/format.pipes';
import { PasswordDialogComponent } from './password-dialog.component';

@Component({
  selector: 'app-profile',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [ReactiveFormsModule, MatButtonModule, MatFormFieldModule, MatInputModule, MatSelectModule, MatTooltipModule, AvatarComponent, IllustrationComponent, FrDatePipe],
  template: `
    <div class="page">
      @if (user(); as u) {
        <section class="id card">
          <app-avatar [first]="editing() ? form.value.first_name ?? '' : u.first_name" [last]="editing() ? form.value.last_name ?? '' : u.last_name"
            [styleIndex]="editing() ? (form.value.avatar_style ?? 0) : u.avatar_style" [size]="88" />
          <div class="id__text">
            <h1>{{ u.first_name }} {{ u.last_name }}</h1>
            <p class="muted">{{ u.email }}</p>
            <div class="row"><span class="badge royal"><span class="material-symbols-rounded">badge</span>{{ u.role_label }}</span>
              <span class="subtle">Membre depuis le {{ u.date_joined | frDate }}</span></div>
          </div>
          <div class="id__actions">
            @if (!editing()) {
              <button mat-flat-button type="button" (click)="startEdit()"><span class="material-symbols-rounded">edit</span>Modifier le profil</button>
              <button mat-stroked-button type="button" (click)="changePassword()"><span class="material-symbols-rounded">key</span>Mot de passe</button>
            }
          </div>
          <app-illustration name="profile" class="id__ill" />
        </section>

        @if (!editing()) {
          <div class="grid2">
            <section class="card">
              <h2>Identité</h2>
              <dl class="facts">
                <div><dt>Prénom</dt><dd>{{ u.first_name }}</dd></div>
                <div><dt>Nom</dt><dd>{{ u.last_name }}</dd></div>
                <div><dt>Email</dt><dd>{{ u.email }}</dd></div>
                <div><dt>Rôle</dt><dd>{{ u.role_label }}</dd></div>
              </dl>
            </section>
            @if (isStudent()) {
              <section class="card">
                <h2>Parcours académique</h2>
                <dl class="facts">
                  <div><dt>Niveau d'étude</dt><dd [class.nr]="!u.niveau_etude">{{ labelOf(niveaux, u.niveau_etude) || 'Non renseigné' }}</dd></div>
                  <div><dt>Filière</dt><dd [class.nr]="!u.filiere">{{ labelOf(filieres, u.filiere) || 'Non renseigné' }}</dd></div>
                </dl>
              </section>
              <section class="card span2">
                <h2>Orientation</h2>
                <div class="block"><h4>Centres d'intérêt</h4>
                  @if (u.centres_interet.length) { <div class="row">@for (c of u.centres_interet; track c) { <span class="badge violet">{{ domainLabel(c) }}</span> }</div> }
                  @else { <p class="nr">Non renseigné</p> }
                </div>
                <div class="block"><h4>Objectifs de carrière</h4>
                  <p [class.nr]="!u.objectifs_carriere">{{ u.objectifs_carriere || 'Non renseigné' }}</p></div>
                <div class="block"><h4>Compétences</h4>
                  @if (u.competences.length) { <div class="row">@for (c of u.competences; track c) { <span class="badge teal">{{ c }}</span> }</div> }
                  @else { <p class="nr">Non renseigné</p> }
                </div>
              </section>
            }
          </div>
        } @else {
          <form class="card edit" [formGroup]="form" (ngSubmit)="save()" novalidate>
            <div class="row-between"><h2>Modifier mon profil</h2><span class="subtle">Les champs marqués d'un astérisque sont obligatoires.</span></div>
            <fieldset><legend>Avatar</legend>
              <div class="avatars" role="radiogroup" aria-label="Style d'avatar">
                @for (s of avatarStyles; track $index) {
                  <button type="button" role="radio" class="av" [attr.aria-checked]="form.value.avatar_style === $index" [class.on]="form.value.avatar_style === $index"
                    (click)="form.controls.avatar_style.setValue($index)" [attr.aria-label]="'Style ' + ($index + 1)"
                    [style.background]="'linear-gradient(135deg,' + s[0] + ',' + s[1] + ')'"></button>
                }
              </div>
            </fieldset>
            <fieldset><legend>Identité</legend>
              <div class="fields3">
                <mat-form-field><mat-label>Prénom</mat-label><input matInput formControlName="first_name" required />
                  @if (form.controls.first_name.invalid) { <mat-error>{{ serverErrors()['first_name'] || 'Le prénom est obligatoire.' }}</mat-error> }</mat-form-field>
                <mat-form-field><mat-label>Nom</mat-label><input matInput formControlName="last_name" required />
                  @if (form.controls.last_name.invalid) { <mat-error>{{ serverErrors()['last_name'] || 'Le nom est obligatoire.' }}</mat-error> }</mat-form-field>
                <mat-form-field><mat-label>Email</mat-label><input matInput type="email" formControlName="email" required />
                  @if (form.controls.email.invalid) { <mat-error>{{ serverErrors()['email'] || 'Email invalide.' }}</mat-error> }</mat-form-field>
              </div>
            </fieldset>
            @if (isStudent()) {
              <fieldset><legend>Parcours académique</legend>
                <div class="fields2">
                  <mat-form-field><mat-label>Niveau d'étude</mat-label>
                    <mat-select formControlName="niveau_etude"><mat-option [value]="null">Non renseigné</mat-option>
                      @for (n of niveaux; track n.code) { <mat-option [value]="n.code">{{ n.label }}</mat-option> }</mat-select></mat-form-field>
                  <mat-form-field><mat-label>Filière</mat-label>
                    <mat-select formControlName="filiere"><mat-option [value]="null">Non renseigné</mat-option>
                      @for (f of filieres; track f.code) { <mat-option [value]="f.code">{{ f.label }}</mat-option> }</mat-select></mat-form-field>
                </div>
              </fieldset>
              <fieldset><legend>Centres d'intérêt</legend>
                <div class="chips">
                  @for (d of domaines; track d.code) {
                    <button type="button" class="chip-toggle" [class.is-on]="interests().includes(d.code)" (click)="toggleInterest(d.code)" [attr.aria-pressed]="interests().includes(d.code)">
                      <span class="material-symbols-rounded">{{ d.icon }}</span>{{ d.label }}</button>
                  }
                </div>
              </fieldset>
              <fieldset><legend>Objectifs et compétences</legend>
                <mat-form-field><mat-label>Objectifs de carrière</mat-label>
                  <textarea matInput formControlName="objectifs_carriere" rows="3" maxlength="1000" placeholder="Ex. : devenir ingénieur cloud et automatiser des infrastructures"></textarea>
                  <mat-hint align="end">{{ (form.value.objectifs_carriere ?? '').length }} / 1000</mat-hint></mat-form-field>
                <div class="skills">
                  <mat-form-field><mat-label>Ajouter une compétence</mat-label>
                    <input matInput #skill (keydown.enter)="addSkill(skill.value); skill.value = ''; $event.preventDefault()" maxlength="80" placeholder="Ex. : Python, SQL, Linux" />
                    <button mat-icon-button matSuffix type="button" (click)="addSkill(skill.value); skill.value = ''" aria-label="Ajouter la compétence"><span class="material-symbols-rounded">add</span></button>
                  </mat-form-field>
                  <div class="row">@for (c of skills(); track c) {
                    <span class="badge teal skill">{{ c }}<button type="button" (click)="removeSkill(c)" [attr.aria-label]="'Retirer ' + c"><span class="material-symbols-rounded">close</span></button></span>
                  }</div>
                </div>
              </fieldset>
            }
            @if (error()) { <div class="dlg-error" role="alert"><span class="material-symbols-rounded">error</span>{{ error() }}</div> }
            <div class="edit__foot">
              <button mat-button type="button" (click)="cancel()" [disabled]="saving()">Annuler</button>
              <button mat-flat-button type="submit" [disabled]="saving() || form.pristine && !dirtyExtra()">
                @if (saving()) { <span class="btn-spinner"></span> }Enregistrer</button>
            </div>
          </form>
        }
      }
    </div>
  `,
  styles: `
    .id { display: grid; grid-template-columns: auto 1fr auto 180px; gap: var(--sp-5); align-items: center; margin-bottom: var(--sp-4); overflow: hidden; }
    .id__text { display: grid; gap: 4px; } .id h1 { font-size: var(--fs-2xl); }
    .id__actions { display: flex; gap: 8px; flex-wrap: wrap; }
    .id__actions .material-symbols-rounded, .edit .material-symbols-rounded { font-size: 18px; margin-right: 4px; }
    .grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: var(--sp-4); }
    .span2 { grid-column: span 2; }
    .facts { display: grid; gap: 12px; margin: var(--sp-3) 0 0; }
    .facts div { display: grid; grid-template-columns: 140px 1fr; gap: 8px; }
    .facts dt { color: var(--text-muted); font-size: var(--fs-sm); } .facts dd { margin: 0; font-weight: 550; }
    .block { margin-top: var(--sp-4); display: grid; gap: 8px; } .block h4 { color: var(--text-muted); font-weight: 600; font-size: var(--fs-sm); font-family: var(--font-body); }
    .edit { display: grid; gap: var(--sp-4); }
    fieldset { border: 0; padding: 0; margin: 0; display: grid; gap: var(--sp-2); }
    legend { font-family: var(--font-display); font-weight: 650; color: var(--text-title); margin-bottom: var(--sp-2); font-size: var(--fs-md); }
    .fields3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: var(--sp-3); }
    .fields2 { display: grid; grid-template-columns: repeat(2, 1fr); gap: var(--sp-3); }
    .chips { display: flex; flex-wrap: wrap; gap: 8px; }
    .avatars { display: flex; gap: 10px; flex-wrap: wrap; }
    .av { width: 40px; height: 40px; border-radius: 30%; border: 3px solid transparent; cursor: pointer; outline-offset: 2px; transition: transform var(--dur); }
    .av:hover { transform: scale(1.08); } .av.on { border-color: var(--surface); box-shadow: 0 0 0 2px var(--c-royal); }
    .skill { padding-right: 2px; } .skill button { border: 0; background: none; color: inherit; cursor: pointer; display: grid; place-items: center; padding: 0 2px; }
    .skill .material-symbols-rounded { font-size: 15px !important; margin: 0 !important; }
    .edit__foot { display: flex; justify-content: flex-end; gap: 8px; border-top: 1px solid var(--border); padding-top: var(--sp-4); }
    @media (max-width: 1000px) { .id { grid-template-columns: auto 1fr; } .id__actions { grid-column: span 2; } .id__ill { display: none; } }
    @media (max-width: 760px) { .grid2, .fields3, .fields2 { grid-template-columns: 1fr; } .span2 { grid-column: auto; } .facts div { grid-template-columns: 1fr; gap: 0; } }
  `,
})
export class ProfileComponent {
  private auth = inject(AuthService);
  private fb = inject(FormBuilder);
  private toast = inject(ToastService);
  private dialog = inject(DialogService);
  readonly user = this.auth.currentUser;
  readonly isStudent = this.auth.isStudent;
  readonly niveaux = NIVEAUX_ETUDE;
  readonly filieres = FILIERES;
  readonly domaines = DOMAINES;
  readonly avatarStyles = AVATAR_STYLES;
  readonly labelOf = labelOf;
  readonly domainLabel = (c: string) => DOMAIN_MAP[c]?.label ?? c;

  readonly editing = signal(false);
  readonly saving = signal(false);
  readonly error = signal('');
  readonly serverErrors = signal<Record<string, string>>({});
  readonly interests = signal<string[]>([]);
  readonly skills = signal<string[]>([]);
  readonly dirtyExtra = signal(false);

  readonly form = this.fb.group({
    first_name: ['', [Validators.required, Validators.maxLength(100)]],
    last_name: ['', [Validators.required, Validators.maxLength(100)]],
    email: ['', [Validators.required, Validators.email]],
    niveau_etude: [null as string | null],
    filiere: [null as string | null],
    objectifs_carriere: [''],
    avatar_style: [0],
  });

  constructor() {
    this.auth.me().subscribe({ error: () => undefined });
  }

  startEdit(): void {
    const u = this.user();
    if (!u) return;
    this.form.reset({
      first_name: u.first_name, last_name: u.last_name, email: u.email,
      niveau_etude: u.niveau_etude || null, filiere: u.filiere || null,
      objectifs_carriere: u.objectifs_carriere || '', avatar_style: u.avatar_style ?? 0,
    });
    this.interests.set([...u.centres_interet]);
    this.skills.set([...u.competences]);
    this.dirtyExtra.set(false);
    this.error.set('');
    this.editing.set(true);
  }

  cancel(): void {
    if (!this.form.dirty && !this.dirtyExtra()) { this.editing.set(false); return; }
    this.dialog.confirm({ title: 'Abandonner les modifications ?', message: 'Les changements non enregistrés seront perdus.',
      icon: 'undo', tone: 'warning', confirmLabel: 'Abandonner', cancelLabel: 'Continuer la saisie' })
      .subscribe((ok) => { if (ok) this.editing.set(false); });
  }

  toggleInterest(code: string): void {
    this.interests.update((l) => (l.includes(code) ? l.filter((c) => c !== code) : [...l, code]));
    this.dirtyExtra.set(true);
  }
  addSkill(value: string): void {
    const v = value.trim();
    if (!v || this.skills().some((s) => s.toLowerCase() === v.toLowerCase())) return;
    if (this.skills().length >= 20) { this.toast.warning('20 compétences au maximum.'); return; }
    this.skills.update((l) => [...l, v]);
    this.dirtyExtra.set(true);
  }
  removeSkill(value: string): void {
    this.skills.update((l) => l.filter((s) => s !== value));
    this.dirtyExtra.set(true);
  }

  save(): void {
    if (this.form.invalid) { this.form.markAllAsTouched(); return; }
    this.saving.set(true);
    this.error.set('');
    const v = this.form.getRawValue();
    const payload: Record<string, unknown> = {
      first_name: v.first_name?.trim(), last_name: v.last_name?.trim(), email: v.email?.trim(), avatar_style: v.avatar_style,
    };
    if (this.isStudent()) {
      Object.assign(payload, { niveau_etude: v.niveau_etude, filiere: v.filiere, objectifs_carriere: v.objectifs_carriere,
        centres_interet: this.interests(), competences: this.skills() });
    }
    this.auth.updateProfile(payload).subscribe({
      next: () => { this.saving.set(false); this.editing.set(false); this.toast.success('Profil enregistré.'); },
      error: (err) => {
        this.saving.set(false);
        const fields = fieldErrors(err);
        this.serverErrors.set(fields);
        for (const key of Object.keys(fields)) this.form.get(key)?.setErrors({ server: true });
        this.error.set(apiError(err, "Le profil n'a pas pu être enregistré."));
      },
    });
  }

  changePassword(): void {
    this.dialog.open(PasswordDialogComponent, undefined, { width: '460px' });
  }
}

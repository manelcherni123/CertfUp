import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatTabsModule } from '@angular/material/tabs';

import { CertificationDetail } from '../core/models/models';
import { CatalogService } from '../core/services/api.services';
import { ToastService } from '../core/services/toast.service';
import { DOMAINES, apiError, fieldErrors } from '../core/utils/format';

const lines = (v: string | null | undefined) => (v ?? '').split('\n').map((s) => s.trim()).filter(Boolean);
const toNum = (v: unknown) => (v === '' || v === null || v === undefined ? null : Number(v));
const toBool = (v: unknown) => (v === 'true' ? true : v === 'false' ? false : null);
const fromBool = (v: boolean | null | undefined) => (v === true ? 'true' : v === false ? 'false' : '');

/** US05 — add / edit a certification sheet. Every edited field is tagged
 *  "added by the administration" server-side (provenance). */
@Component({
  selector: 'app-certification-edit-dialog',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [ReactiveFormsModule, MatDialogModule, MatButtonModule, MatFormFieldModule, MatInputModule, MatSelectModule, MatTabsModule],
  template: `
    <form class="dlg" [formGroup]="form" (ngSubmit)="save()" novalidate>
      <header class="dlg-head"><span class="dlg-icon"><span class="material-symbols-rounded">{{ data ? 'edit' : 'add_circle' }}</span></span>
        <div><h2>{{ data ? 'Modifier la fiche' : 'Ajouter une certification' }}</h2>
          <p>{{ data ? data.nom : 'Ne saisissez que des informations vérifiées : laissez vide ce qui est inconnu (« Non renseigné »).' }}</p></div></header>
      <div class="dlg-body">
        <mat-tab-group animationDuration="150ms" mat-stretch-tabs="false">
          <mat-tab label="Général"><div class="grid">
            <mat-form-field><mat-label>Référence catalogue</mat-label><input matInput formControlName="code" required />
              @if (err('code')) { <mat-error>{{ err('code') }}</mat-error> }</mat-form-field>
            <mat-form-field><mat-label>Code d'examen officiel</mat-label><input matInput formControlName="code_examen" /></mat-form-field>
            <mat-form-field class="span2"><mat-label>Nom officiel</mat-label><input matInput formControlName="nom" required />
              @if (err('nom')) { <mat-error>{{ err('nom') }}</mat-error> }</mat-form-field>
            <mat-form-field><mat-label>Fournisseur</mat-label><input matInput formControlName="fournisseur" required />
              @if (err('fournisseur')) { <mat-error>{{ err('fournisseur') }}</mat-error> }</mat-form-field>
            <mat-form-field><mat-label>Domaine</mat-label><mat-select formControlName="domaine" required>
              @for (d of domaines; track d.code) { <mat-option [value]="d.code">{{ d.label }}</mat-option> }</mat-select></mat-form-field>
            <mat-form-field><mat-label>Sous-domaine</mat-label><input matInput formControlName="sous_domaine" /></mat-form-field>
            <mat-form-field><mat-label>Niveau</mat-label><mat-select formControlName="niveau"><mat-option [value]="null">Non renseigné</mat-option>
              <mat-option value="debutant">Débutant</mat-option><mat-option value="intermediaire">Intermédiaire</mat-option><mat-option value="avance">Avancé</mat-option></mat-select></mat-form-field>
            <mat-form-field><mat-label>Statut chez l'éditeur</mat-label><mat-select formControlName="statut_editeur"><mat-option [value]="null">Non renseigné</mat-option>
              <mat-option value="active">Proposée</mat-option><mat-option value="retiree">Retirée</mat-option></mat-select></mat-form-field>
            <mat-form-field><mat-label>Image (URL, facultatif)</mat-label><input matInput formControlName="image" /><mat-hint>Sinon, un visuel original est généré.</mat-hint></mat-form-field>
          </div></mat-tab>
          <mat-tab label="Présentation"><div class="grid">
            <mat-form-field class="span2"><mat-label>Description</mat-label><textarea matInput rows="4" formControlName="description" [required]="!data"></textarea>
              @if (err('description')) { <mat-error>{{ err('description') }}</mat-error> }</mat-form-field>
            <mat-form-field class="span2"><mat-label>Objectifs (un par ligne)</mat-label><textarea matInput rows="3" formControlName="objectifs"></textarea></mat-form-field>
            <mat-form-field class="span2"><mat-label>Public cible</mat-label><textarea matInput rows="2" formControlName="public_cible"></textarea></mat-form-field>
            <mat-form-field><mat-label>Compétences (une par ligne)</mat-label><textarea matInput rows="4" formControlName="competences"></textarea></mat-form-field>
            <mat-form-field><mat-label>Prérequis (un par ligne)</mat-label><textarea matInput rows="4" formControlName="prerequis"></textarea></mat-form-field>
            <mat-form-field><mat-label>Débouchés (un par ligne)</mat-label><textarea matInput rows="3" formControlName="debouches"></textarea></mat-form-field>
            <mat-form-field><mat-label>Technologies (une par ligne)</mat-label><textarea matInput rows="3" formControlName="technologies"></textarea></mat-form-field>
            <mat-form-field><mat-label>Volume de préparation (heures)</mat-label><input matInput type="number" min="1" formControlName="duree_preparation_heures" /></mat-form-field>
            <mat-form-field><mat-label>Durée de préparation (semaines)</mat-label><input matInput type="number" min="1" formControlName="duree_preparation_semaines" /></mat-form-field>
          </div></mat-tab>
          <mat-tab label="Examen"><div class="grid">
            <mat-form-field><mat-label>Durée (minutes)</mat-label><input matInput type="number" min="1" formControlName="duree_examen_minutes" /></mat-form-field>
            <mat-form-field><mat-label>Nombre de questions</mat-label><input matInput type="number" min="1" formControlName="nombre_questions" /></mat-form-field>
            <mat-form-field><mat-label>Note de réussite</mat-label><input matInput formControlName="note_reussite" placeholder="Ex. : 700 / 1000" /></mat-form-field>
            <mat-form-field><mat-label>Langues</mat-label><input matInput formControlName="langue_examen" /></mat-form-field>
            <mat-form-field class="span2"><mat-label>Format</mat-label><textarea matInput rows="2" formControlName="format_examen"></textarea></mat-form-field>
            <mat-form-field class="span2"><mat-label>Modalités</mat-label><textarea matInput rows="2" formControlName="modalites_examen"></textarea></mat-form-field>
          </div></mat-tab>
          <mat-tab label="Finances et sources"><div class="grid">
            <mat-form-field><mat-label>Valeur indicative</mat-label><input matInput type="number" min="0" step="0.01" formControlName="valeur_indicative" />
              <mat-hint>Tarif public de l'éditeur, pas un montant étudiant.</mat-hint></mat-form-field>
            <mat-form-field><mat-label>Devise (ISO)</mat-label><input matInput formControlName="devise" maxlength="3" placeholder="USD, EUR, TND" />
              @if (err('devise')) { <mat-error>{{ err('devise') }}</mat-error> }</mat-form-field>
            <mat-form-field><mat-label>Montant payé par l'étudiant</mat-label><input matInput type="number" min="0" step="0.01" formControlName="prix_etudiant" />
              <mat-hint>Uniquement s'il est officiellement établi.</mat-hint></mat-form-field>
            <mat-form-field><mat-label>Incluse dans les frais TEK-UP</mat-label><mat-select formControlName="incluse_frais_tekup">
              <mat-option value="">Non renseigné</mat-option><mat-option value="true">Oui</mat-option><mat-option value="false">Non</mat-option></mat-select></mat-form-field>
            <mat-form-field><mat-label>Prise en charge par une bourse</mat-label><mat-select formControlName="incluse_bourse">
              <mat-option value="">Non renseigné</mat-option><mat-option value="true">Oui</mat-option><mat-option value="false">Non</mat-option></mat-select></mat-form-field>
            <mat-form-field class="span2"><mat-label>Lien officiel</mat-label><input matInput type="url" formControlName="source_url" /></mat-form-field>
            <mat-form-field class="span2"><mat-label>Guide d'examen officiel (lien)</mat-label><input matInput type="url" formControlName="guide_officiel_url" placeholder="https://learn.microsoft.com/…/study-guide" />
              <mat-hint>Page ou PDF de l'éditeur : les modules et leurs poids en seront extraits automatiquement.</mat-hint></mat-form-field>
            <mat-form-field class="span2"><mat-label>Page fournisseur</mat-label><input matInput type="url" formControlName="provider_url" /></mat-form-field>
          </div></mat-tab>
        </mat-tab-group>
        @if (error()) { <div class="dlg-error" role="alert"><span class="material-symbols-rounded">error</span>{{ error() }}</div> }
      </div>
      <footer class="dlg-foot">
        <button mat-button type="button" mat-dialog-close [disabled]="saving()">Annuler</button>
        <button mat-flat-button type="submit" [disabled]="saving()">@if (saving()) {<span class="btn-spinner"></span>}{{ data ? 'Enregistrer les modifications' : 'Ajouter la certification' }}</button>
      </footer>
    </form>
  `,
  styles: `
    .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 4px 12px; padding: 16px 2px 4px; }
    .span2 { grid-column: span 2; }
    @media (max-width: 600px) { .grid { grid-template-columns: 1fr; } .span2 { grid-column: auto; } }
  `,
})
export class CertificationEditDialogComponent {
  readonly data = inject<CertificationDetail | null>(MAT_DIALOG_DATA);
  private ref = inject(MatDialogRef<CertificationEditDialogComponent>);
  private catalog = inject(CatalogService);
  private toast = inject(ToastService);
  private fb = inject(FormBuilder);
  readonly domaines = DOMAINES;
  readonly saving = signal(false);
  readonly error = signal('');
  readonly server = signal<Record<string, string>>({});

  private c = this.data;
  readonly form = this.fb.group({
    code: [this.c?.code ?? '', [Validators.required, Validators.maxLength(40)]],
    code_examen: [this.c?.code_examen ?? ''],
    nom: [this.c?.nom ?? '', [Validators.required, Validators.maxLength(200)]],
    fournisseur: [this.c?.fournisseur ?? '', [Validators.required, Validators.maxLength(100)]],
    domaine: [this.c?.domaine ?? 'cloud', Validators.required],
    sous_domaine: [this.c?.sous_domaine ?? ''],
    niveau: [this.c?.niveau ?? null],
    statut_editeur: [this.c?.statut_editeur ?? null],
    image: [this.c?.image ?? ''],
    description: [this.c?.description ?? ''],
    objectifs: [(this.c?.objectifs ?? []).join('\n')],
    public_cible: [this.c?.public_cible ?? ''],
    competences: [(this.c?.competences ?? []).join('\n')],
    prerequis: [(this.c?.prerequis ?? []).join('\n')],
    debouches: [(this.c?.debouches ?? []).join('\n')],
    technologies: [(this.c?.technologies ?? []).join('\n')],
    duree_preparation_heures: [this.c?.duree_preparation_heures ?? null as number | null],
    duree_preparation_semaines: [this.c?.duree_preparation_semaines ?? null as number | null],
    duree_examen_minutes: [this.c?.duree_examen_minutes ?? null as number | null],
    nombre_questions: [this.c?.nombre_questions ?? null as number | null],
    note_reussite: [this.c?.note_reussite ?? ''],
    langue_examen: [this.c?.langue_examen ?? ''],
    format_examen: [this.c?.format_examen ?? ''],
    modalites_examen: [this.c?.modalites_examen ?? ''],
    valeur_indicative: [this.c?.valeur_indicative ?? null as string | null],
    devise: [this.c?.devise ?? ''],
    prix_etudiant: [this.c?.prix_etudiant ?? null as string | null],
    incluse_frais_tekup: [fromBool(this.c?.incluse_frais_tekup)],
    incluse_bourse: [fromBool(this.c?.incluse_bourse)],
    source_url: [this.c?.source_url ?? ''],
    guide_officiel_url: [this.c?.guide_officiel_url ?? ''],
    provider_url: [this.c?.provider_url ?? ''],
  });

  err(field: string): string {
    const ctrl = this.form.get(field);
    if (this.server()[field]) return this.server()[field];
    if (ctrl?.hasError('required')) return 'Ce champ est obligatoire.';
    return '';
  }

  save(): void {
    if (!this.data && !(this.form.value.description ?? '').trim()) {
      this.form.controls.description.setErrors({ required: true });
    }
    if (this.form.invalid) { this.form.markAllAsTouched(); this.error.set('Vérifiez les champs obligatoires (onglets Général et Présentation).'); return; }
    const v = this.form.getRawValue();
    const text = (s: string | null | undefined) => (s ?? '').trim() || null;
    const payload: Record<string, unknown> = {
      code: v.code?.trim(), code_examen: text(v.code_examen), nom: v.nom?.trim(), fournisseur: v.fournisseur?.trim(), domaine: v.domaine,
      sous_domaine: text(v.sous_domaine), niveau: v.niveau, statut_editeur: v.statut_editeur, image: text(v.image),
      description: text(v.description), objectifs: lines(v.objectifs), public_cible: text(v.public_cible), competences: lines(v.competences),
      prerequis: lines(v.prerequis), debouches: lines(v.debouches), technologies: lines(v.technologies),
      duree_preparation_heures: toNum(v.duree_preparation_heures), duree_preparation_semaines: toNum(v.duree_preparation_semaines),
      duree_examen_minutes: toNum(v.duree_examen_minutes), nombre_questions: toNum(v.nombre_questions), note_reussite: text(v.note_reussite),
      langue_examen: text(v.langue_examen), format_examen: text(v.format_examen), modalites_examen: text(v.modalites_examen),
      valeur_indicative: v.valeur_indicative === null || v.valeur_indicative === '' ? null : String(v.valeur_indicative),
      devise: text(v.devise), prix_etudiant: v.prix_etudiant === null || v.prix_etudiant === '' ? null : String(v.prix_etudiant),
      incluse_frais_tekup: toBool(v.incluse_frais_tekup), incluse_bourse: toBool(v.incluse_bourse),
      source_url: text(v.source_url), guide_officiel_url: text(v.guide_officiel_url), provider_url: text(v.provider_url),
    };
    this.saving.set(true);
    this.error.set('');
    const call = this.data ? this.catalog.update(this.data.id, payload) : this.catalog.create(payload);
    call.subscribe({
      next: (c) => { this.toast.success(this.data ? 'Fiche enregistrée.' : 'Certification ajoutée.'); this.ref.close(c); },
      error: (e) => {
        this.saving.set(false);
        const f = fieldErrors(e);
        this.server.set(f);
        for (const k of Object.keys(f)) this.form.get(k)?.setErrors({ server: true });
        this.error.set(apiError(e));
      },
    });
  }
}

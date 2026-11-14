import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { Observable } from 'rxjs';

import { Chapitre, ModuleFormation, Ressource } from '../core/models/models';
import { CatalogService } from '../core/services/api.services';
import { ToastService } from '../core/services/toast.service';
import { apiError } from '../core/utils/format';

export type ProgrammeItemData =
  | { kind: 'module'; certification: number; item?: ModuleFormation }
  | { kind: 'chapitre'; module: ModuleFormation; item?: Chapitre }
  | { kind: 'ressource'; certification: number; module?: ModuleFormation | null; chapitre?: Chapitre | null; item?: Ressource; modules: ModuleFormation[] };

const lines = (v: string | null | undefined) => (v ?? '').split('\n').map((s) => s.trim()).filter(Boolean);
const num = (v: unknown) => (v === '' || v === null || v === undefined ? null : Number(v));

/** Add / edit a module, a chapter or a pedagogical resource (US05). */
@Component({
  selector: 'app-programme-item-dialog',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [ReactiveFormsModule, MatDialogModule, MatButtonModule, MatFormFieldModule, MatInputModule, MatSelectModule],
  template: `
    <form class="dlg" [formGroup]="form" (ngSubmit)="save()" novalidate>
      <header class="dlg-head"><span class="dlg-icon" [class]="d.kind === 'ressource' ? 'teal' : d.kind === 'chapitre' ? 'violet' : 'royal'">
        <span class="material-symbols-rounded">{{ d.kind === 'module' ? 'view_module' : d.kind === 'chapitre' ? 'article' : 'link' }}</span></span>
        <div><h2>{{ title }}</h2><p>{{ subtitle }}</p></div></header>
      <div class="dlg-body stack-sm">
        <mat-form-field><mat-label>Titre</mat-label><input matInput formControlName="titre" required />
          @if (form.controls.titre.invalid) { <mat-error>Le titre est obligatoire.</mat-error> }</mat-form-field>
        <mat-form-field><mat-label>Description</mat-label><textarea matInput rows="2" formControlName="description"></textarea></mat-form-field>
        @if (d.kind === 'module') {
          <mat-form-field><mat-label>Objectifs (un par ligne)</mat-label><textarea matInput rows="3" formControlName="objectifs"></textarea></mat-form-field>
          <div class="two">
            <mat-form-field><mat-label>Durée estimée (minutes)</mat-label><input matInput type="number" min="1" formControlName="duree" />
              <mat-hint>Laisser vide si inconnue.</mat-hint></mat-form-field>
            <mat-form-field><mat-label>Pondération à l'examen</mat-label><input matInput formControlName="poids" placeholder="Ex. : 20–25 %" /></mat-form-field>
          </div>
          <mat-form-field><mat-label>Source (URL)</mat-label><input matInput type="url" formControlName="url" /></mat-form-field>
        }
        @if (d.kind === 'chapitre') {
          <mat-form-field><mat-label>Contenu (un point par ligne)</mat-label><textarea matInput rows="5" formControlName="contenu"></textarea></mat-form-field>
          <mat-form-field><mat-label>Compétences associées (une par ligne)</mat-label><textarea matInput rows="2" formControlName="competences"></textarea></mat-form-field>
          <mat-form-field><mat-label>Durée estimée (minutes)</mat-label><input matInput type="number" min="1" formControlName="duree" /><mat-hint>Laisser vide si inconnue.</mat-hint></mat-form-field>
        }
        @if (d.kind === 'ressource') {
          <div class="two">
            <mat-form-field><mat-label>Type</mat-label><mat-select formControlName="type">
              <mat-option value="lien">Lien officiel</mat-option><mat-option value="cours">Cours</mat-option><mat-option value="document">Document</mat-option>
              <mat-option value="video">Vidéo</mat-option><mat-option value="exercice">Exercice</mat-option><mat-option value="autre">Autre</mat-option></mat-select></mat-form-field>
            <mat-form-field><mat-label>Rattachée au module</mat-label><mat-select formControlName="module">
              <mat-option [value]="null">Certification entière</mat-option>
              @for (m of $any(d).modules; track m.id) { <mat-option [value]="m.id">{{ m.ordre }}. {{ m.titre }}</mat-option> }</mat-select></mat-form-field>
          </div>
          <mat-form-field><mat-label>URL</mat-label><input matInput type="url" formControlName="url" />
            @if (form.controls.url.hasError('pattern')) { <mat-error>Saisissez une URL commençant par http:// ou https://</mat-error> }</mat-form-field>
          <mat-form-field><mat-label>Source</mat-label><input matInput formControlName="source" placeholder="Éditeur, site officiel…" /></mat-form-field>
        }
        @if (error()) { <div class="dlg-error" role="alert"><span class="material-symbols-rounded">error</span>{{ error() }}</div> }
      </div>
      <footer class="dlg-foot">
        <button mat-button type="button" mat-dialog-close [disabled]="saving()">Annuler</button>
        <button mat-flat-button type="submit" [disabled]="saving()">@if (saving()) {<span class="btn-spinner"></span>}Enregistrer</button>
      </footer>
    </form>
  `,
  styles: `.two { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; } @media (max-width: 560px) { .two { grid-template-columns: 1fr; } }`,
})
export class ProgrammeItemDialogComponent {
  readonly d = inject<ProgrammeItemData>(MAT_DIALOG_DATA);
  private ref = inject(MatDialogRef<ProgrammeItemDialogComponent>);
  private catalog = inject(CatalogService);
  private toast = inject(ToastService);
  private fb = inject(FormBuilder);
  readonly saving = signal(false);
  readonly error = signal('');
  readonly title: string;
  readonly subtitle: string;
  readonly form;

  constructor() {
    const d = this.d;
    const verb = d.item ? 'Modifier' : 'Ajouter';
    this.title = `${verb} ${d.kind === 'module' ? 'un module' : d.kind === 'chapitre' ? 'un chapitre' : 'une ressource'}`;
    this.subtitle = d.kind === 'chapitre' ? `Module : ${d.module.titre}` : 'Ne saisissez que des informations vérifiées.';
    const m = d.kind === 'module' ? d.item : undefined;
    const c = d.kind === 'chapitre' ? d.item : undefined;
    const r = d.kind === 'ressource' ? d.item : undefined;
    this.form = this.fb.group({
      titre: [d.item?.titre ?? '', [Validators.required, Validators.maxLength(255)]],
      description: [d.item?.description ?? ''],
      objectifs: [(m?.objectifs ?? []).join('\n')],
      duree: [(m?.duree_estimee_minutes ?? c?.duree_estimee_minutes ?? null) as number | null, Validators.min(1)],
      poids: [m?.poids_examen ?? ''],
      contenu: [c?.contenu ?? ''],
      competences: [(c?.competences ?? []).join('\n')],
      type: [r?.type_ressource ?? 'lien'],
      module: [(r?.module ?? (d.kind === 'ressource' ? d.module?.id : null) ?? null) as number | null],
      url: [(r?.url ?? m?.source_url ?? '') as string, Validators.pattern(/^(https?:\/\/.+)?$/)],
      source: [r?.source ?? ''],
    });
  }

  save(): void {
    if (this.form.invalid) { this.form.markAllAsTouched(); return; }
    const v = this.form.getRawValue();
    const text = (s: string | null | undefined) => (s ?? '').trim() || null;
    const d = this.d;
    let call: Observable<unknown>;
    if (d.kind === 'module') {
      const body = { certification: d.certification, titre: v.titre!.trim(), description: text(v.description), objectifs: lines(v.objectifs),
        duree_estimee_minutes: num(v.duree), poids_examen: text(v.poids), source_url: text(v.url) };
      call = d.item ? this.catalog.updateModule(d.item.id, body) : this.catalog.createModule(body);
    } else if (d.kind === 'chapitre') {
      const body = { module: d.module.id, titre: v.titre!.trim(), description: text(v.description), contenu: text(v.contenu),
        competences: lines(v.competences), duree_estimee_minutes: num(v.duree) };
      call = d.item ? this.catalog.updateChapter(d.item.id, body) : this.catalog.createChapter(body);
    } else {
      const body = { certification: d.certification, module: v.module, chapitre: d.chapitre?.id ?? d.item?.chapitre ?? null, titre: v.titre!.trim(),
        description: text(v.description), type_ressource: v.type ?? 'lien', url: text(v.url), source: text(v.source) };
      call = d.item ? this.catalog.updateResource(d.item.id, body) : this.catalog.createResource(body);
    }
    this.saving.set(true);
    this.error.set('');
    call.subscribe({
      next: (res) => { this.toast.success('Enregistré.'); this.ref.close(res); },
      error: (e) => { this.saving.set(false); this.error.set(apiError(e)); },
    });
  }
}

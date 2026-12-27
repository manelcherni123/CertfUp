import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { RouterLink } from '@angular/router';

import { EligibiliteResultat, IssueResultat, ResultatDeclare } from '../core/models/models';
import { ResultsService } from '../core/services/api.services';
import { apiError, isoDate } from '../core/utils/format';
import { CertVisualComponent } from '../shared/components/cert-visual.component';
import { FrDatePipe } from '../shared/pipes/format.pipes';

/** US21 — déclaration du résultat obtenu à l'examen officiel. */
@Component({
  selector: 'app-declare-result-dialog',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [FormsModule, RouterLink, MatDialogModule, MatButtonModule, MatFormFieldModule, MatInputModule,
            CertVisualComponent, FrDatePipe],
  template: `
    <div class="dlg">
      <header class="dlg-head"><span class="dlg-icon"><span class="material-symbols-rounded">verified</span></span>
        <div><h2>{{ step() === 'done' ? 'Résultat déclaré' : 'Déclarer un résultat d’examen' }}</h2>
          <p>{{ step() === 'form' ? 'Indiquez le résultat obtenu et joignez le document qui le justifie.' : step() === 'confirm' ? 'Vérifiez votre déclaration avant de l’envoyer.' : 'L’administration va examiner votre déclaration et votre justificatif.' }}</p></div></header>
      <div class="dlg-body">
        @if (loading()) { <div class="skeleton" style="height:120px"></div> }
        @else if (!eligible().length && step() === 'form') {
          <div class="callout info"><span class="material-symbols-rounded">info</span>
            <div>Aucune certification éligible : vous pouvez déclarer un résultat pour une certification <strong>en cours</strong> de votre parcours, sans déclaration déjà en attente ou validée.
              <a routerLink="/parcours" mat-dialog-close>Voir mon parcours</a></div></div>
        } @else if (step() === 'form') {
          <label class="field-label">Certification</label>
          <div class="choices" role="radiogroup" aria-label="Certification">
            @for (e of eligible(); track e.parcours_id) {
              <button type="button" role="radio" class="choice" [class.on]="selectedId() === e.certification.id" [attr.aria-checked]="selectedId() === e.certification.id" (click)="selectedId.set(e.certification.id)">
                <app-cert-visual size="mini" [domain]="e.certification.domaine" [provider]="e.certification.fournisseur" [code]="e.certification.code" />
                <span class="grow"><strong>{{ e.certification.nom }}</strong>
                  <span class="subtle">{{ e.certification.fournisseur }}@if (e.demande_acceptee) { · demande {{ e.demande_acceptee.reference }} acceptée }</span></span>
                <span class="material-symbols-rounded">{{ selectedId() === e.certification.id ? 'radio_button_checked' : 'radio_button_unchecked' }}</span>
              </button>
            }
          </div>
          @if (touched() && !selected()) { <p class="err">Sélectionnez une certification.</p> }
          <label class="field-label">Résultat obtenu</label>
          <div class="issues" role="radiogroup" aria-label="Résultat">
            <button type="button" role="radio" class="issue" [class.on]="issue === 'reussi'" [attr.aria-checked]="issue === 'reussi'" (click)="issue = 'reussi'">
              <span class="material-symbols-rounded">check_circle</span><strong>Réussi</strong>
            </button>
            <button type="button" role="radio" class="issue" [class.on]="issue === 'non_reussi'" [attr.aria-checked]="issue === 'non_reussi'" (click)="issue = 'non_reussi'">
              <span class="material-symbols-rounded">cancel</span><strong>Non réussi</strong>
            </button>
          </div>
          <div class="fields">
            <mat-form-field><mat-label>Date de l'examen</mat-label>
              <input matInput type="date" [(ngModel)]="dateExamen" [max]="maxDate" [min]="minDate" />
              <mat-error>Indiquez une date valide, au plus aujourd'hui.</mat-error></mat-form-field>
            <mat-form-field><mat-label>Score obtenu / 100 (facultatif)</mat-label>
              <input matInput type="number" min="0" max="100" step="0.01" [(ngModel)]="score" placeholder="Ex. 82.5" /></mat-form-field>
            <mat-form-field><mat-label>Référence de l'attestation ou du relevé (facultatif)</mat-label>
              <input matInput maxlength="120" [(ngModel)]="referenceAttestation" placeholder="Numéro figurant sur votre attestation" /></mat-form-field>
            <mat-form-field><mat-label>Précisions (facultatif)</mat-label>
              <textarea matInput rows="3" maxlength="2000" [(ngModel)]="commentaire" placeholder="Centre d'examen, session, remarques…"></textarea>
              <mat-hint align="end">{{ commentaire.length }} / 2000</mat-hint></mat-form-field>
          </div>
          <label class="field-label" for="justificatif">Document justificatif <span class="required">*</span></label>
          <div class="upload" [class.has-file]="!!file()">
            <input id="justificatif" type="file" accept=".pdf,.png,.jpg,.jpeg,.webp,application/pdf,image/png,image/jpeg,image/webp" (change)="onFile($event)" />
            @if (file(); as f) {
              <div class="file-info"><span class="material-symbols-rounded">description</span>
                <span class="grow"><strong>{{ f.name }}</strong><span class="subtle">{{ formatSize(f.size) }}</span></span>
                <button type="button" class="remove" (click)="clearFile()" aria-label="Retirer le fichier"><span class="material-symbols-rounded">close</span></button>
              </div>
            } @else {
              <div class="upload-hint"><span class="material-symbols-rounded">upload_file</span>
                <span>Attestation, relevé de notes ou capture officielle du résultat.<br><span class="subtle">PDF, PNG, JPG ou WEBP · 10 Mo maximum</span></span>
              </div>
            }
          </div>
          @if (touched() && !file()) { <p class="err">Joignez un document justificatif.</p> }
        } @else if (step() === 'confirm') {
          <div class="recap">
            <div><span class="subtle">Certification</span><strong>{{ selected()?.certification?.nom }}</strong></div>
            <div><span class="subtle">Résultat</span><strong>{{ issue === 'reussi' ? 'Réussi' : 'Non réussi' }}</strong></div>
            <div><span class="subtle">Date de l'examen</span><strong>{{ dateExamen | frDate }}</strong></div>
            <div><span class="subtle">Score</span><strong>{{ score !== null ? (score + ' / 100') : 'Non renseigné' }}</strong></div>
            <div><span class="subtle">Attestation</span><strong>{{ referenceAttestation || 'Non renseignée' }}</strong></div>
            <div><span class="subtle">Justificatif joint</span><strong>{{ file()?.name }} ({{ formatSize(file()?.size || 0) }})</strong></div>
          </div>
          <p class="subtle">Le statut initial sera « En attente de validation ». L'administration consultera votre justificatif avant de confirmer ou refuser la déclaration.</p>
        } @else if (created(); as d) {
          <div class="done"><span class="material-symbols-rounded icon-fill">fact_check</span>
            <p>Référence de votre déclaration</p><strong class="ref">{{ d.reference }}</strong>
            <span class="badge warning">{{ d.statut_label }}</span></div>
        }
        @if (error()) { <div class="dlg-error" role="alert"><span class="material-symbols-rounded">error</span>{{ error() }}</div> }
      </div>
      <footer class="dlg-foot">
        @switch (step()) {
          @case ('form') { <button mat-button type="button" mat-dialog-close>Annuler</button>
            <button mat-flat-button type="button" (click)="next()" [disabled]="!eligible().length">Continuer</button> }
          @case ('confirm') { <button mat-button type="button" (click)="step.set('form')" [disabled]="saving()">Modifier</button>
            <button mat-flat-button type="button" (click)="submit()" [disabled]="saving()">@if (saving()) {<span class="btn-spinner"></span>}Confirmer et déclarer</button> }
          @default { <button mat-flat-button type="button" (click)="ref.close(created())">Fermer</button> }
        }
      </footer>
    </div>
  `,
  styles: `
    .choices, .issues { display: grid; gap: 8px; }
    .issues { grid-template-columns: 1fr 1fr; margin-top: 4px; }
    .choice, .issue { display: flex; gap: 12px; align-items: center; padding: 10px; border-radius: var(--r-md); border: 1.5px solid var(--border-strong); background: var(--surface);
      cursor: pointer; font: inherit; color: inherit; text-align: left; transition: border-color var(--dur), background var(--dur);
      strong { display: block; color: var(--text-title); } .subtle { display: block; } > .material-symbols-rounded { color: var(--c-royal); }
      &.on { border-color: var(--c-royal); background: var(--c-royal-soft); } }
    .field-label { display: block; font-size: var(--fs-sm); font-weight: 600; color: var(--text-title); margin: 10px 0 6px; }
    .required { color: var(--c-error); }
    .upload { position: relative; border: 1.5px dashed var(--border-strong); border-radius: var(--r-md); background: var(--surface-2);
      padding: 12px; transition: border-color var(--dur), background var(--dur);
      input[type=file] { position: absolute; inset: 0; z-index: 1; opacity: 0; cursor: pointer; width: 100%; height: 100%; }
      &.has-file { border-style: solid; border-color: var(--c-teal); background: var(--c-teal-soft); } }
    .upload-hint { display: flex; gap: 10px; align-items: center; font-size: var(--fs-sm); color: var(--text);
      > .material-symbols-rounded { color: var(--c-royal); font-size: 28px; } }
    .file-info { display: flex; gap: 10px; align-items: center; font-size: var(--fs-sm); pointer-events: none;
      > .material-symbols-rounded { color: var(--c-teal); }
      .remove { pointer-events: auto; position: relative; z-index: 2; border: 0; background: transparent; color: var(--text-muted); cursor: pointer; padding: 4px; } }
    .fields { display: grid; gap: 8px; margin-top: 12px; }
    .recap { display: grid; gap: 10px; div { display: grid; padding: 10px 12px; border-radius: var(--r-sm); background: var(--surface-2); } }
    .done { display: grid; justify-items: center; gap: 6px; text-align: center; padding: 12px 0; animation: appear 360ms var(--ease) both;
      > .material-symbols-rounded { font-size: 52px; color: var(--c-success); } }
    .ref { font-family: var(--font-display); font-size: var(--fs-2xl); color: var(--text-title); letter-spacing: .02em; }
    .err { color: var(--c-error); font-size: var(--fs-sm); }
  `,
})
export class DeclareResultDialogComponent {
  readonly ref = inject(MatDialogRef<DeclareResultDialogComponent>);
  private service = inject(ResultsService);
  readonly eligible = signal<EligibiliteResultat[]>([]);
  readonly loading = signal(true);
  readonly selectedId = signal<number | null>(null);
  readonly selected = computed(() => this.eligible().find((e) => e.certification.id === this.selectedId()) ?? null);
  readonly step = signal<'form' | 'confirm' | 'done'>('form');
  readonly saving = signal(false);
  readonly error = signal('');
  readonly touched = signal(false);
  readonly created = signal<ResultatDeclare | null>(null);
  readonly file = signal<File | null>(null);
  readonly maxFileSize = 10 * 1024 * 1024;
  readonly maxDate = isoDate(new Date());
  readonly minDate = (() => { const d = new Date(); d.setFullYear(d.getFullYear() - 3); return isoDate(d); })();
  issue: IssueResultat = 'reussi';
  dateExamen = isoDate(new Date());
  score: number | null = null;
  referenceAttestation = '';
  commentaire = '';

  constructor() {
    this.service.eligibility().subscribe({
      next: (l) => { this.eligible.set(l); if (l.length === 1) this.selectedId.set(l[0].certification.id); this.loading.set(false); },
      error: (e) => { this.error.set(apiError(e)); this.loading.set(false); },
    });
  }

  onFile(event: Event): void {
    const input = event.target as HTMLInputElement;
    const selected = input.files?.[0] ?? null;
    this.error.set('');
    if (!selected) { this.file.set(null); return; }
    const ext = selected.name.split('.').pop()?.toLowerCase() ?? '';
    if (!['pdf', 'png', 'jpg', 'jpeg', 'webp'].includes(ext)) {
      this.error.set('Format non accepté : utilisez un PDF, PNG, JPG ou WEBP.');
      this.file.set(null);
      input.value = '';
      return;
    }
    if (selected.size > this.maxFileSize) {
      this.error.set('Le justificatif ne doit pas dépasser 10 Mo.');
      this.file.set(null);
      input.value = '';
      return;
    }
    if (selected.size === 0) {
      this.error.set('Le fichier est vide.');
      this.file.set(null);
      input.value = '';
      return;
    }
    this.file.set(selected);
  }

  clearFile(): void {
    this.file.set(null);
    this.error.set('');
    const input = document.getElementById('justificatif') as HTMLInputElement | null;
    if (input) input.value = '';
  }

  formatSize(bytes: number): string {
    if (bytes < 1024) return `${bytes} o`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} Ko`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} Mo`;
  }

  next(): void {
    this.touched.set(true);
    this.error.set('');
    if (!this.selected() || !this.dateExamen || this.dateExamen > this.maxDate || this.dateExamen < this.minDate) return;
    if (this.score !== null && (this.score < 0 || this.score > 100)) { this.error.set('Le score doit être compris entre 0 et 100.'); return; }
    if (!this.file()) { this.error.set('Joignez un document justificatif.'); return; }
    this.step.set('confirm');
  }

  submit(): void {
    const s = this.selected();
    const fichier = this.file();
    if (!s || !fichier) return;
    this.saving.set(true);
    this.error.set('');
    const form = new FormData();
    form.append('certification_id', String(s.certification.id));
    form.append('issue', this.issue);
    if (this.score !== null) form.append('score', String(this.score));
    form.append('date_examen', this.dateExamen);
    form.append('reference_attestation', this.referenceAttestation.trim());
    form.append('commentaire_etudiant', this.commentaire.trim());
    form.append('justificatif', fichier, fichier.name);
    this.service.create(form).subscribe({
      next: (d) => { this.saving.set(false); this.created.set(d); this.step.set('done'); },
      error: (e) => { this.saving.set(false); this.error.set(apiError(e)); },
    });
  }
}

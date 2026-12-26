import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { ActivatedRoute } from '@angular/router';

import { ResultatDeclare, StatutResultat } from '../core/models/models';
import { ResultsService } from '../core/services/api.services';
import { ToastService } from '../core/services/toast.service';
import { apiError } from '../core/utils/format';
import { EmptyStateComponent } from '../shared/components/empty-state.component';
import { FrDatePipe } from '../shared/pipes/format.pipes';

/** US22/US23 — suivi et validation des résultats déclarés par les étudiants. */
@Component({
  selector: 'app-results-admin',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [FormsModule, MatButtonModule, EmptyStateComponent, FrDatePipe],
  template: `
    <div class="page">
      <header class="page-head">
        <div class="page-head__text">
          <h1>Résultats déclarés par les étudiants</h1>
          <p class="page-head__lead">Consultez les déclarations, puis validez ou refusez chaque résultat. La validation d'un résultat « Réussi » met à jour le parcours de l'étudiant et le notifie automatiquement.</p>
        </div>
      </header>

      @if (error()) { <div class="callout error"><span class="material-symbols-rounded">error</span>{{ error() }}</div> }
      @if (loading()) {
        @for (i of [1, 2, 3]; track i) { <div class="skeleton" style="height:120px;margin-bottom:10px"></div> }
      } @else {
        <div class="filters row">
          <button type="button" class="chip-toggle" [class.is-on]="!statut()" (click)="setStatut('')">Tous ({{ count() }})</button>
          @for (s of statuts(); track s.value) {
            <button type="button" class="chip-toggle" [class.is-on]="statut() === s.value" (click)="setStatut(s.value)">{{ s.label }}</button>
          }
          <input class="search" type="search" [(ngModel)]="q" (ngModelChange)="load()" placeholder="Rechercher un étudiant, une certification, une référence…" />
        </div>
        @if (!items().length) {
          <app-empty-state illustration="requests" title="Aucun résultat déclaré"
            text="Les résultats déclarés par les étudiants apparaîtront ici." />
        } @else {
          <ul class="list">
            @for (r of items(); track r.id) {
              <li class="item appear" [id]="'resultat-' + r.id" [class.focused]="focusId() === r.id" [class.single]="r.statut !== 'en_attente'">
                <div class="item__main">
                  <div class="row"><strong class="ref">{{ r.reference || ('Résultat #' + r.id) }}</strong>
                    <span class="badge" [class]="tone(r.statut)">{{ r.statut_label }}</span>
                    <span class="badge" [class]="r.issue === 'reussi' ? 'success' : 'error'">{{ r.issue_label }}</span></div>
                  <strong>{{ r.certification.nom }}</strong>
                  <span class="subtle">{{ studentLabel(r) }} · examen du {{ r.date_examen | frDate }} · déclaré le {{ r.date_declaration | frDate: 'time' }}</span>
                  <span class="subtle">Score : {{ r.score !== null ? (r.score + ' / 100') : 'Non renseigné' }}@if (r.reference_attestation) { · Attestation : {{ r.reference_attestation }}}@if (r.demande_reference) { · Demande {{ r.demande_reference }}}</span>
                  @if (r.justificatif_url) {
                    <button type="button" class="doc-link" (click)="openJustificatif(r)">
                      <span class="material-symbols-rounded">description</span>Consulter le justificatif · {{ r.justificatif_nom }} ({{ formatSize(r.justificatif_taille) }})
                    </button>
                  }
                  @if (r.commentaire_etudiant) { <p class="subtle"><span class="strong">Étudiant :</span> {{ r.commentaire_etudiant }}</p> }
                  @if (r.commentaire_administration) { <p class="subtle"><span class="strong">Commentaire actuel :</span> {{ r.commentaire_administration }}</p> }
                  @if (r.date_validation) { <span class="subtle">Traité le {{ r.date_validation | frDate: 'time' }}@if (r.valide_par_email) { par {{ r.valide_par_email }}}</span> }
                </div>
                @if (r.statut === 'en_attente') {
                  <div class="item__form">
                    <label class="subtle" [for]="'comment-' + r.id">Commentaire pour l'étudiant</label>
                    <textarea [id]="'comment-' + r.id" rows="2" [ngModel]="commentOf(r.id)"
                      (ngModelChange)="setComment(r.id, $event)" placeholder="Précision sur la décision (optionnelle)"></textarea>
                    <div class="row actions">
                      <button mat-flat-button type="button" class="btn-success" [disabled]="busy() === r.id" (click)="decide(r, 'valide')">
                        <span class="material-symbols-rounded">check_circle</span>Valider</button>
                      <button mat-stroked-button type="button" class="btn-danger" [disabled]="busy() === r.id" (click)="decide(r, 'refuse')">
                        <span class="material-symbols-rounded">cancel</span>Refuser</button>
                    </div>
                  </div>
                }
              </li>
            }
          </ul>
        }
      }
    </div>
  `,
  styles: `
    .filters { margin-bottom: var(--sp-4); flex-wrap: wrap; }
    .search { margin-left: auto; min-width: 240px; flex: 0 1 320px; padding: 8px 12px; border: 1px solid var(--border-strong); border-radius: var(--r-sm);
      background: var(--surface); color: var(--text); font: inherit; font-size: var(--fs-sm); }
    .list { list-style: none; padding: 0; margin: 0; display: grid; gap: var(--sp-3); }
    .item { display: grid; grid-template-columns: minmax(0, 1fr) minmax(280px, 380px); gap: var(--sp-4);
      padding: var(--sp-4); background: var(--surface); border: 1px solid var(--border); border-radius: var(--r-md); }
    .item.single { grid-template-columns: 1fr; }
    .item__main { display: grid; gap: 4px; align-content: start; }
    .strong { color: var(--text-title); }
    .doc-link { justify-self: start; display: inline-flex; align-items: center; gap: 6px; margin-top: 6px; padding: 6px 10px;
      border: 1px solid var(--border-strong); border-radius: var(--r-sm); background: var(--surface-2); color: var(--c-royal);
      font: inherit; font-size: var(--fs-xs); cursor: pointer; &:hover { border-color: var(--c-royal); }
      .material-symbols-rounded { font-size: 16px; } }
    .ref { font-family: var(--font-display); color: var(--text-title); }
    .item__form { display: grid; gap: 6px; align-content: start; }
    textarea { width: 100%; resize: vertical; border: 1px solid var(--border-strong); border-radius: var(--r-sm);
      padding: 8px 10px; font: inherit; font-size: var(--fs-sm); background: var(--surface-2); color: var(--text); }
    .actions { margin-top: 4px; .material-symbols-rounded { font-size: 18px; margin-right: 4px; } }
    .item.focused { border-color: var(--c-gold); box-shadow: 0 0 0 3px var(--c-warning-soft); }
    @media (max-width: 900px) { .item { grid-template-columns: 1fr; } .search { margin-left: 0; } }
  `,
})
export class ResultsAdminComponent {
  private service = inject(ResultsService);
  private toast = inject(ToastService);
  private route = inject(ActivatedRoute);

  readonly items = signal<ResultatDeclare[]>([]);
  readonly statuts = signal<{ value: StatutResultat; label: string }[]>([]);
  readonly comments = signal<Record<number, string>>({});
  readonly statut = signal('');
  readonly q = '';
  readonly count = signal(0);
  readonly loading = signal(true);
  readonly error = signal('');
  readonly busy = signal<number | null>(null);
  readonly focusId = signal<number | null>(null);
  readonly filtered = computed(() => this.items().filter((r) => !this.statut() || r.statut === this.statut()));

  constructor() {
    this.statut.set(this.route.snapshot.queryParamMap.get('statut') || '');
    this.load();
  }

  load(): void {
    this.loading.set(true);
    this.error.set('');
    this.service.adminList({ statut: this.statut() || undefined, q: this.q || undefined }).subscribe({
      next: (r) => {
        this.items.set(r.results);
        this.statuts.set(r.statuts);
        this.count.set(r.count);
        const map: Record<number, string> = {};
        for (const item of r.results) map[item.id] = item.commentaire_administration ?? '';
        this.comments.set(map);
        this.loading.set(false);
        this.focusFromQuery();
      },
      error: (e) => { this.error.set(apiError(e)); this.loading.set(false); },
    });
  }

  setStatut(value: string): void { this.statut.set(value); this.load(); }

  private focusFromQuery(): void {
    const id = Number(this.route.snapshot.queryParamMap.get('resultat'));
    if (!id) return;
    this.focusId.set(id);
    requestAnimationFrame(() => {
      document.getElementById(`resultat-${id}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' });
    });
  }

  studentLabel(r: ResultatDeclare): string { return r.student_name || r.student_email || 'Étudiant'; }
  commentOf(id: number): string { return this.comments()[id] ?? ''; }
  setComment(id: number, value: string): void { this.comments.update((c) => ({ ...c, [id]: value })); }

  openJustificatif(r: ResultatDeclare): void {
    this.service.justificatif(true, r.id).subscribe({
      next: (blob) => {
        const url = URL.createObjectURL(blob);
        window.open(url, '_blank', 'noopener');
        setTimeout(() => URL.revokeObjectURL(url), 60_000);
      },
      error: (e) => this.toast.error(apiError(e, 'Impossible d’ouvrir le justificatif.')),
    });
  }

  formatSize(bytes: number | null): string {
    if (bytes === null) return '';
    if (bytes < 1024) return `${bytes} o`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} Ko`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} Mo`;
  }

  decide(r: ResultatDeclare, statut: 'valide' | 'refuse'): void {
    this.busy.set(r.id);
    this.service.adminDecision(r.id, { statut, commentaire_administration: this.commentOf(r.id) || null }).subscribe({
      next: (updated) => {
        this.items.update((list) => list.map((item) => item.id === r.id ? updated : item));
        this.busy.set(null);
        this.toast.success(`Résultat ${r.reference || '#' + r.id} : ${updated.statut_label}. L'étudiant a été notifié.`);
        this.load();
      },
      error: (e) => { this.busy.set(null); this.toast.error(apiError(e)); },
    });
  }

  tone(s: string): string {
    return ({ en_attente: 'warning', valide: 'success', refuse: 'error' } as Record<string, string>)[s] ?? '';
  }
}

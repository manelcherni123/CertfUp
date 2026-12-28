import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute } from '@angular/router';

import { DemandeExamen } from '../core/models/models';
import { ExamRequestsService } from '../core/services/api.services';
import { ToastService } from '../core/services/toast.service';
import { apiError } from '../core/utils/format';
import { EmptyStateComponent } from '../shared/components/empty-state.component';
import { FrDatePipe } from '../shared/pipes/format.pipes';

@Component({
  selector: 'app-requests-admin',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [FormsModule, MatButtonModule, EmptyStateComponent, FrDatePipe],
  template: `
    <div class="page">
      <header class="page-head">
        <div class="page-head__text">
          <h1>Traitement des demandes d'examen</h1>
          <p class="page-head__lead">Acceptez ou refusez les demandes des étudiants. Chaque changement de statut génère automatiquement une notification pour l'étudiant concerné.</p>
        </div>
      </header>

      @if (error()) { <div class="callout error"><span class="material-symbols-rounded">error</span>{{ error() }}</div> }
      @if (loading()) {
        @for (i of [1, 2, 3]; track i) { <div class="skeleton" style="height:120px;margin-bottom:10px"></div> }
      } @else {
        <div class="filters row">
          <button type="button" class="chip-toggle" [class.is-on]="!statut()" (click)="setStatut('')">Toutes ({{ count() }})</button>
          @for (s of statuts(); track s.value) {
            <button type="button" class="chip-toggle" [class.is-on]="statut() === s.value" (click)="setStatut(s.value)">{{ s.label }}</button>
          }
        </div>
        @if (!items().length) {
          <app-empty-state illustration="requests" title="Aucune demande"
            text="Aucune demande ne correspond à ce statut pour le moment." />
        } @else {
          <ul class="list">
            @for (d of items(); track d.id) {
              <li class="item appear" [id]="'demande-' + d.id" [class.focused]="focusId() === d.id">
                <div class="item__main">
                  <div class="row"><strong class="ref">{{ d.reference }}</strong>
                    <span class="badge" [class]="tone(d.statut)">{{ d.statut_label }}</span></div>
                  <strong>{{ d.certification.nom }}</strong>
                  <span class="subtle">{{ d.certification.fournisseur }} · {{ studentLabel(d) }} · demandée le {{ d.date_demande | frDate: 'time' }}</span>
                  @if (d.informations_complementaires) { <p class="subtle">Informations de l'étudiant : {{ d.informations_complementaires }}</p> }
                  @if (d.commentaire_administration) { <p class="subtle">Commentaire actuel : {{ d.commentaire_administration }}</p> }
                </div>
                <div class="item__form">
                  <label class="subtle" [for]="'comment-' + d.id">Commentaire pour l'étudiant</label>
                  <textarea [id]="'comment-' + d.id" rows="2" [ngModel]="commentOf(d.id)"
                    (ngModelChange)="setComment(d.id, $event)" placeholder="Explication de la décision (optionnelle)"></textarea>
                  <div class="row actions">
                    <button mat-flat-button type="button" class="btn-success" [disabled]="busy() === d.id"
                      (click)="decide(d, 'acceptee')">
                      <span class="material-symbols-rounded">check_circle</span>Accepter</button>
                    <button mat-stroked-button type="button" class="btn-danger" [disabled]="busy() === d.id"
                      (click)="decide(d, 'refusee')">
                      <span class="material-symbols-rounded">cancel</span>Refuser</button>
                    <button mat-button type="button" [disabled]="busy() === d.id || d.statut === 'en_cours_traitement'"
                      (click)="decide(d, 'en_cours_traitement')">En cours de traitement</button>
                  </div>
                </div>
              </li>
            }
          </ul>
        }
      }
    </div>
  `,
  styles: `
    .filters { margin-bottom: var(--sp-4); flex-wrap: wrap; }
    .list { list-style: none; padding: 0; margin: 0; display: grid; gap: var(--sp-3); }
    .item { display: grid; grid-template-columns: minmax(0, 1fr) minmax(280px, 380px); gap: var(--sp-4);
      padding: var(--sp-4); background: var(--surface); border: 1px solid var(--border); border-radius: var(--r-md); }
    .item__main { display: grid; gap: 4px; align-content: start; }
    .ref { font-family: var(--font-display); color: var(--text-title); }
    .item__form { display: grid; gap: 6px; align-content: start; }
    textarea { width: 100%; resize: vertical; border: 1px solid var(--border-strong); border-radius: var(--r-sm);
      padding: 8px 10px; font: inherit; font-size: var(--fs-sm); background: var(--surface-2); color: var(--text); }
    .actions { margin-top: 4px; .material-symbols-rounded { font-size: 18px; margin-right: 4px; } }
    .item.focused { border-color: var(--c-gold); box-shadow: 0 0 0 3px var(--c-warning-soft); }
    @media (max-width: 900px) { .item { grid-template-columns: 1fr; } }
  `,
})
export class RequestsAdminComponent {
  private service = inject(ExamRequestsService);
  private toast = inject(ToastService);
  private route = inject(ActivatedRoute);

  readonly items = signal<DemandeExamen[]>([]);
  readonly statuts = signal<{ value: string; label: string }[]>([]);
  readonly statut = signal('');
  readonly count = signal(0);
  readonly comments = signal<Record<number, string>>({});
  readonly loading = signal(true);
  readonly error = signal('');
  readonly busy = signal<number | null>(null);
  readonly focusId = signal<number | null>(null);

  constructor() {
    this.statut.set(this.route.snapshot.queryParamMap.get('statut') || '');
    this.load();
  }

  load(): void {
    this.loading.set(true);
    this.error.set('');
    this.service.adminList(this.statut() || undefined).subscribe({
      next: (r) => {
        this.items.set(r.results);
        this.statuts.set(r.statuts);
        this.count.set(r.count);
        const map: Record<number, string> = {};
        for (const d of r.results) map[d.id] = d.commentaire_administration ?? '';
        this.comments.set(map);
        this.loading.set(false);
        this.focusFromQuery();
      },
      error: (e) => { this.error.set(apiError(e)); this.loading.set(false); },
    });
  }

  setStatut(value: string): void { this.statut.set(value); this.load(); }

  private focusFromQuery(): void {
    const id = Number(this.route.snapshot.queryParamMap.get('demande'));
    if (!id) return;
    this.focusId.set(id);
    requestAnimationFrame(() => {
      document.getElementById(`demande-${id}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' });
    });
  }

  studentLabel(d: DemandeExamen): string {
    const extra = (d as DemandeExamen & { student_email?: string; student_name?: string });
    return extra.student_name || extra.student_email || 'Étudiant';
  }

  commentOf(id: number): string { return this.comments()[id] ?? ''; }
  setComment(id: number, value: string): void {
    this.comments.update((c) => ({ ...c, [id]: value }));
  }

  decide(d: DemandeExamen, statut: string): void {
    this.busy.set(d.id);
    this.service.adminDecision(d.id, { statut, commentaire_administration: this.commentOf(d.id) || null }).subscribe({
      next: (updated) => {
        this.items.update((list) => list.map((item) => item.id === d.id ? updated : item));
        this.busy.set(null);
        this.toast.success(`Demande ${d.reference} : ${updated.statut_label}. L'étudiant a été notifié.`);
        this.load();
      },
      error: (e) => {
        this.busy.set(null);
        this.toast.error(apiError(e));
      },
    });
  }

  tone(s: string): string {
    return ({ soumise: 'royal', en_attente: 'warning', en_cours_traitement: 'violet', acceptee: 'success', refusee: 'error' } as Record<string, string>)[s] ?? '';
  }
}

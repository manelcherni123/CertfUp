import { ChangeDetectionStrategy, Component, DestroyRef, computed, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatMenuModule } from '@angular/material/menu';
import { MatSelectModule } from '@angular/material/select';
import { MatTooltipModule } from '@angular/material/tooltip';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { Subject, debounceTime } from 'rxjs';

import { CertificationDetail, CertificationSummary } from '../core/models/models';
import { CatalogService } from '../core/services/api.services';
import { DialogService } from '../core/services/dialog.service';
import { ToastService } from '../core/services/toast.service';
import { DOMAINES, apiError } from '../core/utils/format';
import { CertVisualComponent } from '../shared/components/cert-visual.component';
import { EmptyStateComponent } from '../shared/components/empty-state.component';
import { FrDatePipe } from '../shared/pipes/format.pipes';
import { CertificationEditDialogComponent } from './certification-edit-dialog.component';

const PAGE = 20;

@Component({
  selector: 'app-certifications-admin',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [FormsModule, RouterLink, MatButtonModule, MatFormFieldModule, MatSelectModule, MatMenuModule, MatTooltipModule, CertVisualComponent, EmptyStateComponent, FrDatePipe],
  template: `
    <div class="page">
      <header class="page-head">
        <div class="page-head__text"><h1>Gestion des certifications</h1>
          <p class="page-head__lead">Catalogue importé depuis tek-up.de/certif. Les certifications ne sont jamais supprimées : désactivez-les pour les masquer aux étudiants.</p></div>
        <div class="page-head__actions"><button mat-flat-button type="button" (click)="edit(null)"><span class="material-symbols-rounded">add</span>Ajouter une certification</button></div>
      </header>

      <div class="filters">
        <div class="search"><span class="material-symbols-rounded">search</span><label class="sr-only" for="as">Rechercher</label>
          <input id="as" [ngModel]="q()" (ngModelChange)="search$.next($event)" placeholder="Nom, référence, code, fournisseur" /></div>
        <mat-form-field><mat-label>Statut</mat-label><mat-select [ngModel]="statut()" (ngModelChange)="statut.set($event); reload(1)">
          <mat-option value="tous">Toutes</mat-option><mat-option value="actif">Actives</mat-option><mat-option value="inactif">Désactivées</mat-option></mat-select></mat-form-field>
        <mat-form-field><mat-label>Domaine</mat-label><mat-select [ngModel]="domaine()" (ngModelChange)="domaine.set($event); reload(1)">
          <mat-option value="">Tous</mat-option>@for (d of domaines; track d.code) { <mat-option [value]="d.code">{{ d.label }}</mat-option> }</mat-select></mat-form-field>
        <mat-form-field><mat-label>Fiche</mat-label><mat-select [ngModel]="verif()" (ngModelChange)="verif.set($event); reload(1)">
          <mat-option value="">Toutes</mat-option><mat-option value="verifie">Vérifiées</mat-option><mat-option value="partiel">À compléter</mat-option>
          <mat-option value="admin">Complétées</mat-option><mat-option value="hors_catalogue">Hors catalogue</mat-option></mat-select></mat-form-field>
      </div>
      <p class="muted count" aria-live="polite">{{ loading() ? 'Chargement…' : count() + ' certification(s)' }}</p>

      @if (error()) { <app-empty-state illustration="error" title="Chargement impossible" [text]="error()"><button mat-flat-button type="button" (click)="reload(page())">Réessayer</button></app-empty-state> }
      @else {
        <div class="table-wrap">
          <table class="cu-table">
            <thead><tr><th>Certification</th><th>Domaine</th><th>Fiche</th><th>Programme</th><th>Statut</th><th>Mise à jour</th><th><span class="sr-only">Actions</span></th></tr></thead>
            <tbody>
              @if (loading()) { @for (i of [1, 2, 3, 4, 5]; track i) { <tr><td colspan="7"><div class="skeleton" style="height: 28px"></div></td></tr> } }
              @for (c of items(); track c.id) {
                <tr [class.inactive]="!c.est_active">
                  <td><div class="cell-cert"><app-cert-visual size="mini" [domain]="c.domaine" [provider]="c.fournisseur" [code]="c.code" />
                    <div><a [routerLink]="['/certifications', c.id]">{{ c.nom }}</a><span class="subtle">{{ c.fournisseur }}, {{ c.code_examen || c.code }}</span></div></div></td>
                  <td>{{ c.domaine_label }}</td>
                  <td><span class="badge" [class.success]="c.statut_verification === 'verifie'" [class.violet]="c.statut_verification === 'admin'" [class.warning]="c.statut_verification === 'hors_catalogue'" [class.outline]="c.statut_verification === 'partiel'">{{ shortLabel[c.statut_verification] }}</span></td>
                  <td>{{ c.nb_modules ? c.nb_modules + ' modules' : '—' }}</td>
                  <td><span class="badge" [class.success]="c.est_active" [class.error]="!c.est_active">{{ c.est_active ? 'Active' : 'Désactivée' }}</span></td>
                  <td class="subtle">{{ c.updated_at | frDate: 'short' }}</td>
                  <td class="actions">
                    <button mat-icon-button type="button" (click)="editById(c.id)" matTooltip="Modifier la fiche" aria-label="Modifier la fiche"><span class="material-symbols-rounded">edit</span></button>
                    <a mat-icon-button [routerLink]="['/admin/certifications', c.id, 'programme']" matTooltip="Programme, modules et ressources" aria-label="Programme"><span class="material-symbols-rounded">account_tree</span></a>
                    <button mat-icon-button type="button" (click)="toggle(c)" [matTooltip]="c.est_active ? 'Désactiver' : 'Activer'" [attr.aria-label]="c.est_active ? 'Désactiver' : 'Activer'">
                      <span class="material-symbols-rounded">{{ c.est_active ? 'visibility_off' : 'visibility' }}</span></button>
                  </td>
                </tr>
              }
              @if (!loading() && !items().length) { <tr><td colspan="7" class="muted">Aucune certification ne correspond.</td></tr> }
            </tbody>
          </table>
        </div>
        @if (pages() > 1) {
          <nav class="pager" aria-label="Pagination">
            <button mat-stroked-button type="button" [disabled]="page() === 1" (click)="reload(page() - 1)">Précédente</button>
            <span class="muted">Page {{ page() }} sur {{ pages() }}</span>
            <button mat-stroked-button type="button" [disabled]="page() === pages()" (click)="reload(page() + 1)">Suivante</button>
          </nav>
        }
      }
    </div>
  `,
  styles: `
    .page-head__actions .material-symbols-rounded { font-size: 19px; margin-right: 4px; }
    .filters { display: grid; grid-template-columns: 2fr 1fr 1fr 1fr; gap: 10px; align-items: start; }
    .search { display: flex; align-items: center; gap: 8px; height: 56px; padding: 0 14px; border: 1px solid var(--border-strong); border-radius: var(--r-sm); background: var(--surface);
      color: var(--text-subtle); input { border: 0; outline: 0; background: none; font: inherit; color: var(--text); width: 100%; } &:focus-within { border-color: var(--c-royal); } }
    .count { margin: 4px 0 12px; }
    .cell-cert { display: flex; gap: 10px; align-items: center; min-width: 260px; a { font-weight: 600; text-decoration: none; display: block; } .subtle { display: block; } }
    tr.inactive td { opacity: .6; } tr.inactive td.actions { opacity: 1; }
    .actions { white-space: nowrap; text-align: right; }
    .pager { display: flex; justify-content: center; gap: 12px; align-items: center; margin-top: var(--sp-4); }
    @media (max-width: 900px) { .filters { grid-template-columns: 1fr 1fr; } .search { grid-column: span 2; } }
  `,
})
export class CertificationsAdminComponent {
  private catalog = inject(CatalogService);
  private dialog = inject(DialogService);
  private toast = inject(ToastService);
  private route = inject(ActivatedRoute);
  private router = inject(Router);
  readonly domaines = DOMAINES;
  readonly shortLabel: Record<string, string> = { verifie: 'Vérifiée', partiel: 'À compléter', admin: 'Complétée', non_verifie: 'Non vérifiée', hors_catalogue: 'Hors catalogue' };
  readonly items = signal<CertificationSummary[]>([]);
  readonly count = signal(0);
  readonly page = signal(1);
  readonly loading = signal(true);
  readonly error = signal('');
  readonly q = signal('');
  readonly statut = signal('tous');
  readonly domaine = signal('');
  readonly verif = signal('');
  readonly pages = computed(() => Math.max(1, Math.ceil(this.count() / PAGE)));
  readonly search$ = new Subject<string>();
  private req = 0;

  constructor() {
    const qp = this.route.snapshot.queryParamMap;
    this.q.set(qp.get('q') ?? '');
    this.verif.set(qp.get('verification') ?? '');
    this.search$.pipe(debounceTime(300), takeUntilDestroyed(inject(DestroyRef))).subscribe((v) => { this.q.set(v); this.reload(1); });
    this.reload(1);
    if (qp.get('creer')) setTimeout(() => this.edit(null));
    const toEdit = qp.get('modifier');
    if (toEdit) setTimeout(() => this.editById(Number(toEdit)));
    if (qp.get('creer') || toEdit) this.router.navigate([], { queryParams: { creer: null, modifier: null }, queryParamsHandling: 'merge', replaceUrl: true });
  }

  reload(page: number): void {
    const id = ++this.req;
    this.page.set(page);
    this.loading.set(true);
    this.catalog.list({ search: this.q(), statut: this.statut(), domaine: this.domaine(), statut_verification: this.verif(), page, page_size: PAGE, ordering: 'nom' }).subscribe({
      next: (r) => { if (id === this.req) { this.items.set(r.results); this.count.set(r.count); this.loading.set(false); } },
      error: (e) => { if (id === this.req) { this.error.set(apiError(e)); this.loading.set(false); } },
    });
  }

  editById(id: number): void {
    this.catalog.detail(id).subscribe({ next: (c) => this.edit(c), error: (e) => this.toast.error(apiError(e)) });
  }

  edit(c: CertificationDetail | null): void {
    this.dialog.open(CertificationEditDialogComponent, c, { width: '780px' }).afterClosed().subscribe((res) => { if (res) this.reload(this.page()); });
  }

  toggle(c: CertificationSummary): void {
    const activate = !c.est_active;
    this.dialog.confirm({
      title: activate ? 'Activer cette certification ?' : 'Désactiver cette certification ?',
      message: activate ? `« ${c.nom} » sera de nouveau visible dans le catalogue étudiant.`
        : `« ${c.nom} » ne sera plus visible par les étudiants. Les parcours existants sont conservés.`,
      icon: activate ? 'visibility' : 'visibility_off', tone: activate ? 'success' : 'warning',
      confirmLabel: activate ? 'Activer' : 'Désactiver',
      action: () => this.catalog.setActive(c.id, activate),
    }).subscribe((ok) => { if (ok) { this.toast.success(activate ? 'Certification activée.' : 'Certification désactivée.'); this.reload(this.page()); } });
  }
}

import { ChangeDetectionStrategy, Component, DestroyRef, computed, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { ActivatedRoute, Router } from '@angular/router';
import { Subject, debounceTime, distinctUntilChanged } from 'rxjs';

import { CatalogOptions, CertificationSummary } from '../core/models/models';
import { CatalogService } from '../core/services/api.services';
import { AuthService } from '../core/services/auth.service';
import { DOMAINES, apiError } from '../core/utils/format';
import { CertCardComponent } from '../shared/components/cert-card.component';
import { EmptyStateComponent } from '../shared/components/empty-state.component';
import { SkeletonCardsComponent } from '../shared/components/skeleton-cards.component';
import { DiscussionComponent } from '../discussions/discussion.component';
const PAGE_SIZE = 12;

@Component({
  selector: 'app-catalog',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [FormsModule, MatButtonModule, MatFormFieldModule, MatInputModule, MatSelectModule, CertCardComponent, EmptyStateComponent, SkeletonCardsComponent],
  template: `
    <div class="page">
      <header class="page-head">
        <div class="page-head__text">
          <h1>Catalogue des certifications</h1>
          <p class="page-head__lead">Les certifications proposées par TEK-UP, relevées sur le site officiel
            <a href="https://tek-up.de/certif/" target="_blank" rel="noopener">tek-up.de/certif</a>.
            Une information absente de la source officielle est indiquée « Non renseigné ».</p>
        </div>
      </header>

      <div class="search-bar">
        <span class="material-symbols-rounded" aria-hidden="true">search</span>
        <label for="q" class="sr-only">Rechercher</label>
        <input id="q" [ngModel]="q()" (ngModelChange)="search$.next($event)" placeholder="Nom, code d'examen, fournisseur ou sous-domaine" autocomplete="off" />
        @if (q()) { <button type="button" class="clear" (click)="search$.next(''); q.set(''); reload(1)" aria-label="Effacer la recherche"><span class="material-symbols-rounded">close</span></button> }
      </div>

      <nav class="domains" aria-label="Domaines">
        <button type="button" class="chip-toggle" [class.is-on]="!domaine()" (click)="setDomaine('')">Tous les domaines</button>
        @for (d of domainChips(); track d.code) {
          <button type="button" class="chip-toggle" [class.is-on]="domaine() === d.code" (click)="setDomaine(d.code)" [attr.aria-pressed]="domaine() === d.code">
            <span class="material-symbols-rounded">{{ d.icon }}</span>{{ d.label }}<span class="count">{{ d.count }}</span>
          </button>
        }
      </nav>

      <div class="filters">
        <mat-form-field><mat-label>Sous-domaine</mat-label>
          <mat-select [ngModel]="sousDomaine()" (ngModelChange)="sousDomaine.set($event); reload(1)" [disabled]="!sousOptions().length">
            <mat-option value="">Tous</mat-option>@for (s of sousOptions(); track s) { <mat-option [value]="s">{{ s }}</mat-option> }
          </mat-select></mat-form-field>
        <mat-form-field><mat-label>Fournisseur</mat-label>
          <mat-select [ngModel]="fournisseur()" (ngModelChange)="fournisseur.set($event); reload(1)">
            <mat-option value="">Tous</mat-option>@for (f of options()?.fournisseurs ?? []; track f) { <mat-option [value]="f">{{ f }}</mat-option> }
          </mat-select></mat-form-field>
        <mat-form-field><mat-label>Niveau</mat-label>
          <mat-select [ngModel]="niveau()" (ngModelChange)="niveau.set($event); reload(1)">
            <mat-option value="">Tous</mat-option>@for (n of options()?.niveaux ?? []; track n.value) { <mat-option [value]="n.value">{{ n.label }}</mat-option> }
          </mat-select></mat-form-field>
        <mat-form-field><mat-label>Statut de la fiche</mat-label>
          <mat-select [ngModel]="verif()" (ngModelChange)="verif.set($event); reload(1)">
            <mat-option value="">Tous</mat-option><mat-option value="verifie">Fiche vérifiée</mat-option>
            <mat-option value="partiel">Fiche à compléter</mat-option><mat-option value="admin">Complétée par l'administration</mat-option>
            @if (isAdmin()) { <mat-option value="hors_catalogue">Hors catalogue TEK-UP</mat-option> }
          </mat-select></mat-form-field>
        <mat-form-field><mat-label>Frais TEK-UP</mat-label>
          <mat-select [ngModel]="frais()" (ngModelChange)="frais.set($event); reload(1)">
            <mat-option value="">Indifférent</mat-option><mat-option value="true">Oui</mat-option><mat-option value="false">Non</mat-option>
          </mat-select></mat-form-field>
        <mat-form-field><mat-label>Trier par</mat-label>
          <mat-select [ngModel]="ordering()" (ngModelChange)="ordering.set($event); reload(1)">
            <mat-option value="nom">Nom</mat-option><mat-option value="fournisseur">Fournisseur</mat-option><mat-option value="-updated_at">Mise à jour récente</mat-option>
          </mat-select></mat-form-field>
      </div>

      <div class="results-bar row-between">
        <p class="muted" aria-live="polite">
          @if (loading()) { Chargement… } @else { <strong>{{ count() }}</strong> certification{{ count() > 1 ? 's' : '' }}@if (activeFilters()) { correspondant à vos filtres} }
        </p>
        <div class="row">
          <button type="button" class="chip-toggle" [class.is-on]="examOnly()" (click)="examOnly.set(!examOnly()); reload(1)" [attr.aria-pressed]="examOnly()">
            <span class="material-symbols-rounded">quiz</span>Avec examen blanc</button>
          <button type="button" class="chip-toggle" [class.is-on]="programmeOnly()" (click)="programmeOnly.set(!programmeOnly()); reload(1)" [attr.aria-pressed]="programmeOnly()">
            <span class="material-symbols-rounded">menu_book</span>Programme détaillé</button>
          @if (activeFilters()) { <button mat-button type="button" (click)="resetFilters()">Réinitialiser</button> }
        </div>
      </div>

      @if (error()) {
        <app-empty-state illustration="error" title="Le catalogue n'a pas pu être chargé" [text]="error()">
          <button mat-flat-button type="button" (click)="reload(page())">Réessayer</button>
        </app-empty-state>
      } @else if (loading()) {
        <app-skeleton-cards [count]="6" />
      } @else if (!items().length) {
        <app-empty-state illustration="catalog" title="Aucune certification ne correspond" text="Modifiez votre recherche ou retirez des filtres pour élargir les résultats.">
          <button mat-flat-button type="button" (click)="resetFilters()">Réinitialiser les filtres</button>
        </app-empty-state>
      } @else {
        <div class="grid-cards">
          @for (c of items(); track c.id) { <app-cert-card class="appear" [certification]="c" [showFavorite]="!isAdmin()" /> }
        </div>
        @if (pages() > 1) {
          <nav class="pager" aria-label="Pagination">
            <button mat-stroked-button type="button" [disabled]="page() === 1" (click)="reload(page() - 1)"><span class="material-symbols-rounded">chevron_left</span>Précédente</button>
            <span class="pager__info">Page {{ page() }} sur {{ pages() }}</span>
            <button mat-stroked-button type="button" [disabled]="page() === pages()" (click)="reload(page() + 1)">Suivante<span class="material-symbols-rounded" iconPositionEnd>chevron_right</span></button>
          </nav>
        }
      }
    </div>
  `,
  styles: `
    .search-bar { display: flex; align-items: center; gap: 10px; height: 54px; padding: 0 16px; background: var(--surface);
      border: 1px solid var(--border-strong); border-radius: var(--r-md); margin-bottom: var(--sp-4); color: var(--text-subtle);
      transition: border-color var(--dur), box-shadow var(--dur); }
    .search-bar:focus-within { border-color: var(--c-royal); box-shadow: 0 0 0 4px var(--c-royal-soft); }
    .search-bar input { flex: 1; border: 0; outline: 0; background: none; font: inherit; font-size: var(--fs-md); color: var(--text); min-width: 0; }
    .clear { border: 0; background: none; color: var(--text-muted); cursor: pointer; display: grid; place-items: center; }
    .domains { display: flex; gap: 8px; overflow-x: auto; padding-bottom: 6px; margin-bottom: var(--sp-3); scrollbar-width: thin; }
    .domains .chip-toggle { flex: none; }
    .count { font-size: 11px; font-weight: 700; padding: 0 6px; border-radius: var(--r-pill); background: var(--surface-3); color: var(--text-muted); }
    .chip-toggle.is-on .count { background: rgba(255,255,255,.22); color: var(--on-royal); }
    .filters { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: var(--sp-2); }
    .results-bar { margin: var(--sp-2) 0 var(--sp-4); }
    .pager { display: flex; justify-content: center; align-items: center; gap: var(--sp-3); margin-top: var(--sp-5); }
    .pager__info { color: var(--text-muted); font-size: var(--fs-sm); }
    .pager .material-symbols-rounded { font-size: 20px; }
    @media (max-width: 1200px) { .filters { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
    @media (max-width: 640px) { .filters { grid-template-columns: 1fr 1fr; } }
  `,
})
export class CatalogComponent {
  private catalog = inject(CatalogService);
  private router = inject(Router);
  private route = inject(ActivatedRoute);
  readonly isAdmin = inject(AuthService).isAdmin;

  readonly items = signal<CertificationSummary[]>([]);
  readonly count = signal(0);
  readonly page = signal(1);
  readonly loading = signal(true);
  readonly error = signal('');
  readonly options = signal<CatalogOptions | null>(null);

  readonly q = signal('');
  readonly domaine = signal('');
  readonly sousDomaine = signal('');
  readonly fournisseur = signal('');
  readonly niveau = signal('');
  readonly verif = signal('');
  readonly frais = signal('');
  readonly ordering = signal('nom');
  readonly examOnly = signal(false);
  readonly programmeOnly = signal(false);
  readonly search$ = new Subject<string>();

  readonly pages = computed(() => Math.max(1, Math.ceil(this.count() / PAGE_SIZE)));
  readonly sousOptions = computed(() => {
    const map = this.options()?.sous_domaines ?? {};
    return this.domaine() ? map[this.domaine()] ?? [] : Object.values(map).flat().sort();
  });
  readonly domainChips = computed(() => {
    const counts = new Map((this.options()?.domaines ?? []).map((d) => [d.value, d.count ?? 0]));
    return DOMAINES.map((d) => ({ ...d, count: counts.get(d.code) ?? 0 })).filter((d) => d.count > 0);
  });
  readonly activeFilters = computed(() => !!(this.q() || this.domaine() || this.sousDomaine() || this.fournisseur() || this.niveau()
    || this.verif() || this.frais() || this.examOnly() || this.programmeOnly()));

  private request = 0;

  constructor() {
    const destroyRef = inject(DestroyRef);
    const qp = this.route.snapshot.queryParamMap;
    this.q.set(qp.get('q') ?? '');
    this.domaine.set(qp.get('domaine') ?? '');
    this.fournisseur.set(qp.get('fournisseur') ?? '');
    this.page.set(Number(qp.get('page') ?? 1) || 1);
    this.catalog.options().subscribe({ next: (o) => this.options.set(o), error: () => undefined });
    this.search$.pipe(debounceTime(300), distinctUntilChanged(), takeUntilDestroyed(destroyRef)).subscribe((v) => {
      this.q.set(v);
      this.reload(1);
    });
    this.route.queryParamMap.pipe(takeUntilDestroyed(destroyRef)).subscribe((m) => {
      const q = m.get('q') ?? '';
      if (q !== this.q()) { this.q.set(q); this.reload(1); }
    });
    this.reload(this.page());
  }

  setDomaine(code: string): void {
    this.domaine.set(code);
    this.sousDomaine.set('');
    this.reload(1);
  }

  resetFilters(): void {
    for (const s of [this.q, this.domaine, this.sousDomaine, this.fournisseur, this.niveau, this.verif, this.frais]) s.set('');
    this.examOnly.set(false);
    this.programmeOnly.set(false);
    this.reload(1);
  }

  reload(page: number): void {
    const id = ++this.request;
    this.page.set(page);
    this.loading.set(true);
    this.error.set('');
    this.router.navigate([], { queryParams: { q: this.q() || null, domaine: this.domaine() || null, fournisseur: this.fournisseur() || null, page: page > 1 ? page : null }, replaceUrl: true });
    this.catalog.list({
      search: this.q(), domaine: this.domaine(), sous_domaine: this.sousDomaine(), fournisseur: this.fournisseur(),
      niveau: this.niveau(), statut_verification: this.verif(), incluse_frais_tekup: this.frais(),
      a_examen_blanc: this.examOnly() || null, a_programme: this.programmeOnly() || null,
      ordering: this.ordering(), page, page_size: PAGE_SIZE, statut: this.isAdmin() ? 'actif' : null,
    }).subscribe({
      next: (res) => {
        if (id !== this.request) return;
        this.items.set(res.results);
        this.count.set(res.count);
        this.loading.set(false);
      },
      error: (err) => {
        if (id !== this.request) return;
        this.error.set(apiError(err));
        this.loading.set(false);
      },
    });
  }
}

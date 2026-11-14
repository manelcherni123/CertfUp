import { ChangeDetectionStrategy, Component, effect, inject, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { RouterLink } from '@angular/router';

import { CertificationSummary } from '../core/models/models';
import { FavoritesService } from '../core/services/api.services';
import { DialogService } from '../core/services/dialog.service';
import { apiError } from '../core/utils/format';
import { StartCertificationDialogComponent } from '../learning-path/start-certification-dialog.component';
import { CertCardComponent } from '../shared/components/cert-card.component';
import { EmptyStateComponent } from '../shared/components/empty-state.component';
import { SkeletonCardsComponent } from '../shared/components/skeleton-cards.component';
import { FrDatePipe } from '../shared/pipes/format.pipes';

@Component({
  selector: 'app-favorites',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterLink, MatButtonModule, CertCardComponent, EmptyStateComponent, SkeletonCardsComponent, FrDatePipe],
  template: `
    <div class="page">
      <header class="page-head">
        <div class="page-head__text">
          <h1>Mes favoris</h1>
          <p class="page-head__lead">Les certifications que vous avez mises de côté. Commencer une certification ne la retire pas de vos favoris.</p>
        </div>
        @if (items().length) { <div class="page-head__actions"><span class="badge royal big">{{ items().length }} favori{{ items().length > 1 ? 's' : '' }}</span></div> }
      </header>
      @if (loading()) { <app-skeleton-cards [count]="3" /> }
      @else if (error()) {
        <app-empty-state illustration="error" title="Vos favoris n'ont pas pu être chargés" [text]="error()"><button mat-flat-button type="button" (click)="load()">Réessayer</button></app-empty-state>
      } @else if (!items().length) {
        <app-empty-state illustration="favorites" title="Aucun favori pour l'instant"
          text="Touchez le cœur d'une certification dans le catalogue pour la retrouver ici.">
          <a mat-flat-button routerLink="/certifications">Explorer le catalogue</a>
        </app-empty-state>
      } @else {
        <div class="grid-cards">
          @for (f of items(); track f.id) {
            <div class="fav appear">
              <app-cert-card [certification]="f.certification" />
              <div class="fav__foot">
                <span class="subtle">Ajoutée le {{ f.date_ajout | frDate }}</span>
                @if (!f.certification.statut_parcours || f.certification.statut_parcours === 'abandonnee') {
                  <button mat-stroked-button type="button" (click)="start(f.certification)">Commencer</button>
                }
              </div>
            </div>
          }
        </div>
      }
    </div>
  `,
  styles: `
    .badge.big { font-size: var(--fs-sm); padding: 6px 12px; }
    .fav { display: grid; gap: 8px; align-content: start; }
    .fav__foot { display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 0 4px; min-height: 40px; }
  `,
})
export class FavoritesComponent {
  private favorites = inject(FavoritesService);
  private dialog = inject(DialogService);
  readonly items = signal<{ id: number; date_ajout: string; certification: CertificationSummary }[]>([]);
  readonly loading = signal(true);
  readonly error = signal('');

  constructor() {
    this.load();
    // Removing the heart on this page removes the card (synchronised state).
    effect(() => {
      const change = this.favorites.changed();
      if (change && !change.fav) this.items.update((l) => l.filter((f) => f.certification.id !== change.id));
    });
  }

  load(): void {
    this.loading.set(true);
    this.error.set('');
    this.favorites.list().subscribe({
      next: (r) => { this.items.set(r.results); this.loading.set(false); },
      error: (e) => { this.error.set(apiError(e)); this.loading.set(false); },
    });
  }

  start(c: CertificationSummary): void {
    this.dialog.open(StartCertificationDialogComponent, { certificationId: c.id }, { width: '720px' }).afterClosed().subscribe(() => this.load());
  }
}

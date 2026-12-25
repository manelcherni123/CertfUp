import { ChangeDetectionStrategy, Component, effect, inject, input, model, signal } from '@angular/core';
import { MatTooltipModule } from '@angular/material/tooltip';

import { FavoritesService } from '../../core/services/api.services';
import { ToastService } from '../../core/services/toast.service';
import { apiError } from '../../core/utils/format';

/** Animated heart. Synced across catalogue, detail and favourites pages. */
@Component({
  selector: 'app-favorite-button',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [MatTooltipModule],
  template: `
    <button type="button" class="fav" [class.on]="active()" [class.pop]="pop()" [class.busy]="busy()"
      [attr.aria-pressed]="active()" [attr.aria-label]="label()" [matTooltip]="label()"
      (click)="toggle($event)" [disabled]="busy()">
      <span class="material-symbols-rounded" [class.icon-fill]="active()">favorite</span>
      @if (withText()) { <span class="fav__text">{{ active() ? 'Dans mes favoris' : 'Ajouter aux favoris' }}</span> }
    </button>
  `,
  styles: `
    .fav { display: inline-flex; align-items: center; gap: 6px; border: 1px solid var(--border-strong);
      background: var(--surface); color: var(--text-muted); border-radius: var(--r-pill); height: 36px; min-width: 36px;
      padding: 0 8px; cursor: pointer; font: inherit; font-size: var(--fs-sm); font-weight: 600; justify-content: center;
      transition: color var(--dur), border-color var(--dur), background var(--dur), transform 120ms; }
    .fav:hover { color: var(--c-violet); border-color: var(--c-violet); }
    .fav:active { transform: scale(.92); }
    .fav.on { color: var(--c-violet); border-color: color-mix(in srgb, var(--c-violet) 40%, transparent); background: color-mix(in srgb, var(--c-violet) 10%, var(--surface)); }
    .fav.busy { opacity: .6; cursor: progress; }
    .fav .material-symbols-rounded { font-size: 20px; }
    .fav.pop .material-symbols-rounded { animation: heart 420ms var(--ease); }
    .fav__text { padding-right: 6px; }
    @keyframes heart { 0% { transform: scale(1); } 35% { transform: scale(1.35); } 60% { transform: scale(.9); } 100% { transform: scale(1); } }
  `,
})
export class FavoriteButtonComponent {
  private favorites = inject(FavoritesService);
  private toast = inject(ToastService);
  readonly certificationId = input.required<number>();
  readonly certificationName = input<string>('');
  readonly active = model<boolean>(false);
  readonly withText = input(false);
  readonly busy = signal(false);
  readonly pop = signal(false);
  readonly label = () => (this.active() ? 'Retirer des favoris' : 'Ajouter aux favoris');

  constructor() {
    effect(() => {
      const change = this.favorites.changed();
      if (change && change.id === this.certificationId() && change.fav !== this.active()) this.active.set(change.fav);
    });
  }

  toggle(event: Event): void {
    event.stopPropagation();
    event.preventDefault();
    const next = !this.active();
    this.busy.set(true);
    const call = next ? this.favorites.add(this.certificationId()) : this.favorites.remove(this.certificationId());
    call.subscribe({
      next: () => {
        this.active.set(next);
        this.busy.set(false);
        if (next) { this.pop.set(true); setTimeout(() => this.pop.set(false), 450); }
        const name = this.certificationName() ? `« ${this.certificationName()} »` : 'La certification';
        this.toast.success(next ? `${name} a été ajoutée à vos favoris.` : `${name} a été retirée de vos favoris.`);
      },
      error: (err) => { this.busy.set(false); this.toast.error(apiError(err)); },
    });
  }
}

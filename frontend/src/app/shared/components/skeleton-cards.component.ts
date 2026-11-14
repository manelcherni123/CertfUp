import { ChangeDetectionStrategy, Component, input } from '@angular/core';

@Component({
  selector: 'app-skeleton-cards',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="grid-cards" aria-busy="true" aria-label="Chargement">
      @for (i of items(); track i) {
        <div class="sk card flat"><div class="skeleton sk__img"></div><div class="skeleton sk__l1"></div>
          <div class="skeleton sk__l2"></div><div class="skeleton sk__l3"></div></div>
      }
    </div>
  `,
  styles: `
    .sk { padding: 0; overflow: hidden; display: grid; gap: 10px; padding-bottom: 16px; }
    .sk__img { aspect-ratio: 32/13; border-radius: 0; }
    .sk__l1 { height: 14px; width: 40%; margin: 4px 16px 0; }
    .sk__l2 { height: 18px; width: 80%; margin: 0 16px; }
    .sk__l3 { height: 12px; width: 60%; margin: 0 16px; }
  `,
})
export class SkeletonCardsComponent {
  readonly count = input(6);
  readonly items = () => Array.from({ length: this.count() }, (_, i) => i);
}

import { ChangeDetectionStrategy, Component, computed, input, signal } from '@angular/core';

export interface BarItem {
  label: string;
  value: number;
  sublabel?: string;
  secondary?: number;
  secondaryLabel?: string;
  tone?: string;
}

@Component({
  selector: 'app-bar-chart',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="chart">
      <div class="row-between chart__head">
        <h3>{{ title() }}</h3>
        @if (secondaryLabel()) { <span class="legend">
          <span><i class="dot" [style.background]="'var(--c-royal)'"></i>{{ primaryLabel() }}</span>
          <span><i class="dot" [style.background]="'var(--c-success)'"></i>{{ secondaryLabel() }}</span>
        </span> }
      </div>
      @if (!items().length) {
        <p class="subtle empty">{{ emptyText() }}</p>
      } @else {
        <ul class="bars">
          @for (item of items(); track item.label + $index) {
            <li class="bar-row" [class.is-active]="active() === item.label"
              (mouseenter)="active.set(item.label)" (mouseleave)="active.set(null)">
              <div class="bar-row__meta">
                <span class="bar-row__label" [attr.title]="item.label">{{ item.label }}</span>
                @if (item.sublabel) { <span class="subtle">{{ item.sublabel }}</span> }
                <span class="bar-row__value">
                  <strong>{{ item.value }}</strong>
                  @if (item.secondary !== undefined) { <span class="muted"> / {{ item.secondary }}</span> }
                </span>
              </div>
              <div class="bar-row__track" [attr.title]="tooltip(item)">
                <div class="bar-row__fill" [class]="item.tone || 'royal'" [style.width.%]="pct(item.value)"></div>
                @if (item.secondary !== undefined) {
                  <div class="bar-row__fill secondary" [style.width.%]="pct(item.secondary)"></div>
                }
              </div>
            </li>
          }
        </ul>
      }
    </div>
  `,
  styles: `
    .chart__head { margin-bottom: var(--sp-3); h3 { font-size: var(--fs-md); } }
    .legend { display: flex; gap: 12px; font-size: var(--fs-xs); color: var(--text-muted); }
    .legend span { display: inline-flex; align-items: center; gap: 5px; }
    .dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
    .bars { list-style: none; padding: 0; margin: 0; display: grid; gap: 10px; }
    .bar-row { padding: 4px 6px; margin: 0 -6px; border-radius: var(--r-sm); transition: background var(--dur);
      &.is-active { background: var(--surface-2); } }
    .bar-row__meta { display: flex; align-items: baseline; gap: 8px; margin-bottom: 4px; font-size: var(--fs-sm); }
    .bar-row__label { font-weight: 600; color: var(--text-title); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .bar-row__value { margin-left: auto; white-space: nowrap; strong { color: var(--text-title); } }
    .bar-row__track { display: flex; flex-direction: column; gap: 3px; height: 14px; background: var(--surface-3);
      border-radius: var(--r-pill); overflow: hidden; }
    .bar-row__fill { height: 100%; border-radius: inherit; min-width: 0; transition: width 600ms var(--ease);
      background: var(--c-royal);
      &.success { background: var(--c-success); } &.violet { background: var(--c-violet); }
      &.teal { background: var(--c-teal); } &.warning { background: var(--c-warning); }
      &.error { background: var(--c-error); }
      &.secondary { background: var(--c-success); } }
    .empty { margin: 0; }
  `,
})
export class BarChartComponent {
  readonly title = input.required<string>();
  readonly items = input<BarItem[]>([]);
  readonly primaryLabel = input('');
  readonly secondaryLabel = input('');
  readonly emptyText = input('Aucune donnée disponible.');
  readonly active = signal<string | null>(null);
  readonly max = computed(() => Math.max(1, ...this.items().flatMap((i) => [i.value, i.secondary ?? 0])));

  pct(value: number): number { return Math.round((value / this.max()) * 1000) / 10; }
  tooltip(item: BarItem): string {
    return item.secondary !== undefined
      ? `${item.label} : ${item.value} ${this.primaryLabel()} / ${item.secondary} ${this.secondaryLabel()}`
      : `${item.label} : ${item.value}`;
  }
}

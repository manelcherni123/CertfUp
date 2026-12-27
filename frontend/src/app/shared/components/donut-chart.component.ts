import { ChangeDetectionStrategy, Component, computed, input, signal } from '@angular/core';

export interface DonutItem {
  label: string;
  value: number;
  color: string;
}

@Component({
  selector: 'app-donut-chart',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="chart">
      <div class="row-between chart__head"><h3>{{ title() }}</h3><span class="subtle">Total : {{ total() }}</span></div>
      @if (!total()) {
        <p class="subtle empty">{{ emptyText() }}</p>
      } @else {
        <div class="chart__body">
          <svg class="donut" viewBox="0 0 120 120" role="img" [attr.aria-label]="title()">
            <circle cx="60" cy="60" r="44" fill="none" stroke="var(--surface-3)" stroke-width="18" />
            @for (seg of segments(); track seg.label) {
              <circle cx="60" cy="60" r="44" fill="none" [attr.stroke]="seg.color"
                [attr.stroke-width]="active() === seg.label ? 22 : 18"
                [attr.stroke-dasharray]="seg.dash" [attr.stroke-dashoffset]="seg.offset"
                transform="rotate(-90 60 60)" class="donut__seg"
                (mouseenter)="active.set(seg.label)" (mouseleave)="active.set(null)" />
            }
            <text x="60" y="56" text-anchor="middle" class="donut__value">{{ activeValue() }}</text>
            <text x="60" y="72" text-anchor="middle" class="donut__label">{{ active() || 'total' }}</text>
          </svg>
          <ul class="legend">
            @for (seg of segments(); track seg.label) {
              <li [class.is-active]="active() === seg.label"
                (mouseenter)="active.set(seg.label)" (mouseleave)="active.set(null)">
                <i [style.background]="seg.color"></i>
                <span class="grow">{{ seg.label }}</span>
                <strong>{{ seg.value }}</strong>
                <span class="subtle">{{ seg.pourcentage }} %</span>
              </li>
            }
          </ul>
        </div>
      }
    </div>
  `,
  styles: `
    .chart__head { margin-bottom: var(--sp-3); h3 { font-size: var(--fs-md); } }
    .chart__body { display: flex; gap: var(--sp-4); align-items: center; flex-wrap: wrap; }
    .donut { width: 148px; height: 148px; flex: none; }
    .donut__seg { cursor: pointer; transition: stroke-width 180ms var(--ease), opacity 180ms var(--ease); }
    .donut__value { font: 700 22px var(--font-display); fill: var(--text-title); }
    .donut__label { font: 500 9px var(--font-body); fill: var(--text-muted); text-transform: capitalize; }
    .legend { list-style: none; padding: 0; margin: 0; display: grid; gap: 8px; flex: 1; min-width: 160px; }
    .legend li { display: flex; align-items: center; gap: 8px; font-size: var(--fs-sm); padding: 4px 6px;
      margin: 0 -6px; border-radius: var(--r-sm); cursor: pointer; }
    .legend li.is-active { background: var(--surface-2); }
    .legend i { width: 10px; height: 10px; border-radius: 50%; flex: none; }
    .empty { margin: 0; }
  `,
})
export class DonutChartComponent {
  readonly title = input.required<string>();
  readonly items = input<DonutItem[]>([]);
  readonly emptyText = input('Aucune donnée disponible.');
  readonly active = signal<string | null>(null);
  readonly total = computed(() => this.items().reduce((sum, i) => sum + i.value, 0));
  readonly segments = computed(() => {
    const total = this.total();
    const circumference = 2 * Math.PI * 44;
    let offset = 0;
    return this.items().map((i) => {
      const len = total ? (i.value / total) * circumference : 0;
      const seg = {
        label: i.label, value: i.value, color: i.color,
        pourcentage: total ? Math.round((i.value / total) * 1000) / 10 : 0,
        dash: `${len} ${circumference - len}`,
        offset: -offset,
      };
      offset += len;
      return seg;
    });
  });
  readonly activeValue = computed(() => {
    const label = this.active();
    if (!label) return this.total();
    return this.items().find((i) => i.label === label)?.value ?? this.total();
  });
}

import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';

@Component({
  selector: 'app-progress-ring',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { 'role': 'img', '[attr.aria-label]': 'label()' },
  template: `
    <svg viewBox="0 0 44 44" [style.width.px]="size()" [style.height.px]="size()">
      <circle cx="22" cy="22" r="18" class="track" />
      <circle cx="22" cy="22" r="18" class="bar" [attr.stroke-dasharray]="dash()" />
    </svg>
    <span class="v">{{ value() === null ? '—' : value() + ' %' }}</span>
  `,
  styles: `
    :host { position: relative; display: inline-grid; place-items: center; }
    svg { transform: rotate(-90deg); }
    circle { fill: none; stroke-width: 5; }
    .track { stroke: var(--surface-3); }
    .bar { stroke: var(--c-teal); stroke-linecap: round; transition: stroke-dasharray 700ms var(--ease); }
    .v { position: absolute; font-family: var(--font-display); font-weight: 700; font-size: 13px; color: var(--text-title); }
  `,
})
export class ProgressRingComponent {
  readonly value = input<number | null>(0);
  readonly size = input(64);
  readonly dash = computed(() => `${((this.value() ?? 0) / 100) * 113.1} 113.1`);
  readonly label = computed(() => `Progression ${this.value() ?? 0} %`);
}

import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';

import { initials } from '../../core/utils/format';

export const AVATAR_STYLES = [
  ['#24483A', '#3D6B58'], ['#8F303A', '#B4545E'], ['#142B25', '#24483A'], ['#8A6D2B', '#C3A46A'],
  ['#3D5A6C', '#24483A'], ['#6B4E7A', '#8F303A'], ['#4F6B3A', '#24483A'], ['#5C5E55', '#242523'],
];

@Component({
  selector: 'app-avatar',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { '[style.--a1]': 'colors()[0]', '[style.--a2]': 'colors()[1]', '[style.--size]': 'size() + "px"', 'role': 'img', '[attr.aria-label]': '"Avatar " + text()' },
  template: `{{ text() }}`,
  styles: `
    :host { width: var(--size); height: var(--size); border-radius: 30%; flex: none; display: grid; place-items: center;
      background: linear-gradient(135deg, var(--a1), var(--a2)); color: #fbf8f0; font-family: var(--font-display);
      font-weight: 700; font-size: calc(var(--size) * 0.38); letter-spacing: .02em; user-select: none; }
  `,
})
export class AvatarComponent {
  readonly first = input<string>('');
  readonly last = input<string>('');
  readonly styleIndex = input<number>(0);
  readonly size = input<number>(40);
  readonly text = computed(() => initials(this.first(), this.last()));
  readonly colors = computed(() => AVATAR_STYLES[(this.styleIndex() ?? 0) % AVATAR_STYLES.length]);
}

import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';

import { initials } from '../../core/utils/format';

export const AVATAR_STYLES = [
  ['#2F54EB', '#7C5CFF'], ['#0EA5A4', '#2F54EB'], ['#7C5CFF', '#E0475B'], ['#F08C2A', '#E0475B'],
  ['#22A06B', '#0EA5A4'], ['#0B1E4F', '#2F54EB'], ['#C25BD6', '#7C5CFF'], ['#1B8FB5', '#22A06B'],
];

@Component({
  selector: 'app-avatar',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { '[style.--a1]': 'colors()[0]', '[style.--a2]': 'colors()[1]', '[style.--size]': 'size() + "px"', 'role': 'img', '[attr.aria-label]': '"Avatar " + text()' },
  template: `{{ text() }}`,
  styles: `
    :host { width: var(--size); height: var(--size); border-radius: 30%; flex: none; display: grid; place-items: center;
      background: linear-gradient(135deg, var(--a1), var(--a2)); color: #fff; font-family: var(--font-display);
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

import { ChangeDetectionStrategy, Component, input } from '@angular/core';

export type IllustrationName =
  | 'login' | 'register' | 'home' | 'catalog' | 'recommendations' | 'planning' | 'favorites'
  | 'exams' | 'requests' | 'empty' | 'success' | 'profile' | 'path' | 'admin' | 'error';

/** Original Certi-Up illustrations. Colours come from CSS tokens, so every
 *  scene adapts to the light and dark themes. */
@Component({
  selector: 'app-illustration',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { 'aria-hidden': 'true' },
  template: `
    <svg viewBox="0 0 240 180" [class]="'ill ill--' + name()">
      <ellipse cx="120" cy="158" rx="92" ry="10" class="shadow" />
      <path d="M38 110c-10-46 30-88 82-88s96 32 88 80c-6 38-44 52-88 52S46 146 38 110z" class="blob" />
      @switch (name()) {
        @case ('login') {
          <rect x="58" y="52" width="104" height="70" rx="10" class="paper" transform="rotate(-8 110 87)" />
          <rect x="74" y="44" width="104" height="70" rx="10" class="paper" />
          <rect x="86" y="58" width="30" height="30" rx="8" class="a" />
          <path d="M94 73l5 5 10-10" class="ink-w" />
          <rect x="124" y="60" width="42" height="7" rx="3.5" class="line" />
          <rect x="124" y="74" width="30" height="7" rx="3.5" class="line" />
          <rect x="86" y="96" width="80" height="8" rx="4" class="soft" />
          <path d="M170 92l22 8v14c0 14-10 22-22 27-12-5-22-13-22-27v-14z" class="b" />
          <path d="M162 115l6 6 11-12" class="ink-w" />
        }
        @case ('register') {
          <rect x="56" y="118" width="40" height="22" rx="5" class="soft" />
          <rect x="96" y="96" width="40" height="44" rx="5" class="paper" />
          <rect x="136" y="72" width="40" height="68" rx="5" class="a" />
          <path d="M156 72V30" class="ink" /><path d="M156 30h26l-6 9 6 9h-26" class="c" />
          <circle cx="76" cy="104" r="9" class="b" /><circle cx="116" cy="82" r="9" class="c" />
          <path d="M70 104l4 4 8-8M110 82l4 4 8-8" class="ink-w" />
        }
        @case ('home') {
          <path d="M44 138c30-6 40-30 64-36s38 6 58-30" class="dash" />
          <circle cx="44" cy="138" r="7" class="c" /><circle cx="108" cy="102" r="7" class="a" />
          <circle cx="178" cy="58" r="22" class="b" /><circle cx="178" cy="58" r="13" class="paper-plain" />
          <path d="M172 58l5 5 9-10" class="ink-b" />
          <path d="M166 78l-6 22 18-9 18 9-6-22" class="a" />
        }
        @case ('catalog') {
          @for (t of tiles; track $index) {
            <rect [attr.x]="t[0]" [attr.y]="t[1]" width="40" height="30" rx="6" [class]="t[2]" />
          }
          <circle cx="160" cy="108" r="22" class="glass" /><path d="M176 124l18 18" class="ink thick" />
        }
        @case ('recommendations') {
          <circle cx="116" cy="94" r="50" class="paper" /><circle cx="116" cy="94" r="34" class="soft" />
          <circle cx="116" cy="94" r="18" class="a" /><circle cx="116" cy="94" r="6" class="paper-plain" />
          <path d="M116 94l58-50" class="ink thick" /><path d="M164 40l14-2-2 14" class="c" />
          <path d="M60 40l4 10 10 4-10 4-4 10-4-10-10-4 10-4z" class="b" />
          <path d="M186 110l3 7 7 3-7 3-3 7-3-7-7-3 7-3z" class="c" />
        }
        @case ('planning') {
          <rect x="52" y="40" width="120" height="104" rx="10" class="paper" />
          <rect x="52" y="40" width="120" height="24" rx="10" class="a" /><rect x="52" y="54" width="120" height="10" class="a" />
          @for (c of cal; track $index) {
            <rect [attr.x]="64 + (c % 4) * 26" [attr.y]="74 + floor(c / 4) * 22" width="18" height="14" rx="3" [class]="c === 1 || c === 6 ? 'c' : c === 9 ? 'b' : 'soft'" />
          }
          <circle cx="178" cy="122" r="26" class="paper" /><circle cx="178" cy="122" r="20" class="soft" />
          <path d="M178 108v14l10 6" class="ink thick" />
        }
        @case ('favorites') {
          <rect x="60" y="70" width="80" height="60" rx="10" class="paper" transform="rotate(-6 100 100)" />
          <rect x="82" y="60" width="80" height="60" rx="10" class="paper" />
          <rect x="94" y="72" width="40" height="7" rx="3.5" class="line" /><rect x="94" y="86" width="56" height="7" rx="3.5" class="soft" />
          <path d="M168 66c-8-14-30-10-30 6 0 14 16 24 30 34 14-10 30-20 30-34 0-16-22-20-30-6z" class="heart" />
        }
        @case ('exams') {
          <rect x="62" y="36" width="92" height="112" rx="10" class="paper" />
          <rect x="88" y="28" width="40" height="16" rx="6" class="a" />
          @for (r of [0, 1, 2]; track r) {
            <rect x="76" [attr.y]="60 + r * 26" width="14" height="14" rx="4" [class]="r < 2 ? 'c' : 'soft'" />
            @if (r < 2) { <path [attr.d]="'M79 ' + (67 + r * 26) + 'l3 3 6-6'" class="ink-w" /> }
            <rect x="98" [attr.y]="63 + r * 26" [attr.width]="44 - r * 8" height="8" rx="4" class="line" />
          }
          <circle cx="170" cy="118" r="24" class="b" /><circle cx="170" cy="118" r="17" class="paper-plain" />
          <path d="M170 106v12l8 5M164 90h12" class="ink-b" />
        }
        @case ('requests') {
          <rect x="50" y="62" width="120" height="76" rx="10" class="paper" />
          <path d="M50 70l60 40 60-40" class="ink-line" />
          <circle cx="170" cy="62" r="24" class="a" /><path d="M160 62l7 7 13-14" class="ink-w" />
          <rect x="66" y="118" width="40" height="7" rx="3.5" class="soft" />
        }
        @case ('success') {
          <path d="M100 110l-14 40 18-8 10 16 10-38z" class="b" /><path d="M140 110l14 40-18-8-10 16-10-38z" class="c" />
          <circle cx="120" cy="86" r="38" class="a" /><circle cx="120" cy="86" r="27" class="paper-plain" />
          <path d="M108 86l9 9 16-18" class="ink-b" />
          <rect x="58" y="44" width="8" height="8" rx="2" class="c" transform="rotate(20 62 48)" />
          <rect x="176" y="40" width="8" height="8" rx="2" class="b" transform="rotate(-20 180 44)" />
          <circle cx="190" cy="92" r="4" class="a" /><circle cx="52" cy="100" r="4" class="b" />
        }
        @case ('profile') {
          <rect x="54" y="50" width="132" height="86" rx="12" class="paper" />
          <circle cx="90" cy="86" r="18" class="b" /><rect x="76" y="108" width="28" height="8" rx="4" class="soft" />
          <rect x="120" y="72" width="50" height="8" rx="4" class="line" /><rect x="120" y="88" width="36" height="8" rx="4" class="soft" />
          <rect x="120" y="104" width="44" height="8" rx="4" class="c" />
        }
        @case ('path') {
          <path d="M40 140l50-62 26 30 32-54 52 86z" class="soft" />
          <path d="M60 140c20-20 50-6 62-30s30-20 40-50" class="dash" />
          <path d="M162 60V26" class="ink" /><path d="M162 26h24l-6 8 6 8h-24" class="a" />
          <circle cx="60" cy="140" r="6" class="c" />
        }
        @case ('admin') {
          <rect x="52" y="44" width="136" height="96" rx="12" class="paper" />
          @for (r of [0, 1, 2]; track r) {
            <rect x="70" [attr.y]="64 + r * 24" width="100" height="6" rx="3" class="soft" />
            <circle [attr.cx]="[96, 140, 116][r]" [attr.cy]="67 + r * 24" r="8" [class]="['a', 'b', 'c'][r]" />
          }
        }
        @case ('error') {
          <path d="M120 40l58 100H62z" class="paper" /><path d="M120 76v30" class="ink thick" />
          <circle cx="120" cy="120" r="4" class="ink-dot" />
        }
        @default {
          <path d="M64 86l56-22 56 22v50l-56 20-56-20z" class="paper" />
          <path d="M64 86l56 20 56-20M120 106v50" class="ink-line" />
          <path d="M64 86l-14 22 56 20 14-22z" class="soft" />
          <path d="M100 46l4 9 9 4-9 4-4 9-4-9-9-4 9-4z" class="b" />
        }
      }
    </svg>
  `,
  styles: `
    :host { display: block; }
    svg { width: 100%; height: auto; display: block; overflow: visible; }
    .shadow { fill: var(--ill-soft); opacity: .6; }
    .blob { fill: var(--ill-soft); opacity: .55; }
    .paper { fill: var(--ill-paper); stroke: var(--ill-line); stroke-width: 1.5; }
    .paper-plain { fill: var(--ill-paper); }
    .soft { fill: var(--ill-soft); }
    .line { fill: var(--ill-line); }
    .a { fill: var(--ill-a); } .b { fill: var(--ill-b); } .c { fill: var(--ill-c); }
    .heart { fill: #e0475b; }
    .glass { fill: color-mix(in srgb, var(--ill-paper) 70%, transparent); stroke: var(--ill-a); stroke-width: 5; }
    .ink, .ink-w, .ink-b, .ink-line, .dash { fill: none; stroke-linecap: round; stroke-linejoin: round; }
    .ink { stroke: var(--ill-a); stroke-width: 3; }
    .ink.thick { stroke-width: 6; }
    .ink-w { stroke: #fff; stroke-width: 3.5; }
    .ink-b { stroke: var(--ill-a); stroke-width: 4; }
    .ink-line { stroke: var(--ill-line); stroke-width: 2; }
    .ink-dot { fill: var(--ill-a); }
    .dash { stroke: var(--ill-c); stroke-width: 3; stroke-dasharray: 2 8; }
  `,
})
export class IllustrationComponent {
  readonly name = input<IllustrationName>('empty');
  readonly cal = Array.from({ length: 12 }, (_, i) => i);
  readonly tiles: [number, number, string][] = [
    [50, 44, 'a'], [96, 44, 'paper'], [142, 44, 'b'], [50, 80, 'paper'], [96, 80, 'c'], [50, 116, 'soft'],
  ];
  floor = Math.floor;
}

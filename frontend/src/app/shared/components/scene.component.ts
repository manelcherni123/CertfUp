import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';

export type SceneName = 'academy' | 'board';
let uid = 0;

type Pt = [number, number];
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

/** Génère les cases sombres d'un échiquier en perspective. */
function boardQuads(tl: Pt, tr: Pt, bl: Pt, br: Pt, n = 8): string[] {
  const pt = (r: number, c: number): Pt => {
    const t = Math.pow(r / n, 1.35);
    const xl = lerp(tl[0], bl[0], t), xr = lerp(tr[0], br[0], t), y = lerp(tl[1], bl[1], t);
    return [lerp(xl, xr, c / n), y];
  };
  const out: string[] = [];
  for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) {
    if ((r + c) % 2 === 0) continue;
    const p = [pt(r, c), pt(r, c + 1), pt(r + 1, c + 1), pt(r + 1, c)];
    out.push('M' + p.map((q) => q[0].toFixed(1) + ' ' + q[1].toFixed(1)).join('L') + 'Z');
  }
  return out;
}

/** Livres générés de façon déterministe (aucune image externe). */
function books(x0: number, y0: number, w: number, rows: number, rowH: number, seed: number) {
  let s = seed;
  const rnd = () => ((s = (s * 1664525 + 1013904223) % 4294967296) / 4294967296);
  const fills = ['#8f303a', '#24483a', '#c3a46a', '#3d5a4d', '#6b2330', '#a38a55', '#1f3b31', '#e9dfc9'];
  const list: { x: number; y: number; w: number; h: number; f: string }[] = [];
  for (let r = 0; r < rows; r++) {
    let x = x0;
    const base = y0 + (r + 1) * rowH;
    while (x < x0 + w - 12) {
      const bw = 9 + Math.floor(rnd() * 13), bh = rowH * (0.62 + rnd() * 0.3);
      list.push({ x, y: base - bh, w: Math.min(bw, x0 + w - x), h: bh, f: fills[Math.floor(rnd() * fills.length)] });
      x += bw + 1;
    }
  }
  return list;
}

/**
 * Scène illustrée animée (décor « académie ») : arches de bibliothèque, rayons de lumière,
 * échiquier en perspective, pièces flottantes. Dessin original, couleurs fixes (fond sombre
 * identique en thème clair et sombre). Les animations respectent prefers-reduced-motion.
 */
@Component({
  selector: 'app-scene',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { 'aria-hidden': 'true' },
  template: `
    <svg [attr.viewBox]="name() === 'academy' ? '0 0 800 900' : '0 0 480 300'" preserveAspectRatio="xMidYMid slice" class="sc">
      <defs>
        <linearGradient [attr.id]="id + 'bg'" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#0c1512" /><stop offset=".55" stop-color="#142b25" /><stop offset="1" stop-color="#1c3a2f" />
        </linearGradient>
        <linearGradient [attr.id]="id + 'win'" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#e9dfc9" stop-opacity=".5" /><stop offset="1" stop-color="#c3a46a" stop-opacity=".06" />
        </linearGradient>
        <linearGradient [attr.id]="id + 'ray'" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#e9dfc9" stop-opacity=".28" /><stop offset="1" stop-color="#c3a46a" stop-opacity="0" />
        </linearGradient>
        <linearGradient [attr.id]="id + 'ivory'" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stop-color="#fbf8f0" /><stop offset="1" stop-color="#c9b88f" />
        </linearGradient>
        <linearGradient [attr.id]="id + 'wine'" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stop-color="#b4545e" /><stop offset="1" stop-color="#5d1d27" />
        </linearGradient>
        <radialGradient [attr.id]="id + 'glow'" cx=".5" cy=".5" r=".5">
          <stop offset="0" stop-color="#c3a46a" stop-opacity=".5" /><stop offset="1" stop-color="#c3a46a" stop-opacity="0" />
        </radialGradient>
        <g [attr.id]="id + 'pawn'">
          <circle cx="32" cy="19" r="7" /><rect x="24" y="27" width="16" height="4" rx="2" />
          <path d="M27 31q1 9-4 15h18q-5-6-4-15z" /><rect x="20" y="46" width="24" height="6" rx="2.5" />
        </g>
        <g [attr.id]="id + 'rook'">
          <path d="M21 13h6v5h4v-5h2v5h4v-5h6v14H21z" /><path d="M24 27h16l2 18H22z" /><rect x="19" y="45" width="26" height="6" rx="2" />
        </g>
        <g [attr.id]="id + 'king'">
          <path d="M30 6h4v5h5v4h-5v5h-4v-5h-5v-4h5z" /><path d="M24 25q8-5 16 0l-3 6H27z" />
          <path d="M27 31h10l3 14H24z" /><rect x="20" y="45" width="24" height="6" rx="2" />
        </g>
      </defs>
      <rect width="100%" height="100%" [attr.fill]="'url(#' + id + 'bg)'" />

      @if (name() === 'academy') {
        <!-- Rayons de lumière -->
        <g class="rays">
          <polygon points="330,200 470,200 700,720 90,720" [attr.fill]="'url(#' + id + 'ray)'" />
          <polygon points="70,260 190,260 330,700 -80,700" [attr.fill]="'url(#' + id + 'ray)'" opacity=".7" />
          <polygon points="610,260 730,260 880,700 470,700" [attr.fill]="'url(#' + id + 'ray)'" opacity=".7" />
        </g>
        <!-- Rayonnages -->
        <rect x="0" y="90" width="64" height="470" fill="#0c1512" opacity=".6" />
        <rect x="736" y="90" width="64" height="470" fill="#0c1512" opacity=".6" />
        @for (b of shelfL; track $index) { <rect [attr.x]="b.x" [attr.y]="b.y" [attr.width]="b.w" [attr.height]="b.h" [attr.fill]="b.f" opacity=".75" /> }
        @for (b of shelfR; track $index) { <rect [attr.x]="b.x" [attr.y]="b.y" [attr.width]="b.w" [attr.height]="b.h" [attr.fill]="b.f" opacity=".75" /> }
        <!-- Arches -->
        <g stroke="#c3a46a" stroke-opacity=".55" stroke-width="1.5">
          <path d="M270 520V270a130 130 0 0 1 260 0v250z" [attr.fill]="'url(#' + id + 'win)'" />
          <path d="M70 520V330a80 80 0 0 1 160 0v190z" [attr.fill]="'url(#' + id + 'win)'" opacity=".8" />
          <path d="M570 520V330a80 80 0 0 1 160 0v190z" [attr.fill]="'url(#' + id + 'win)'" opacity=".8" />
        </g>
        <g stroke="#c3a46a" stroke-opacity=".3" stroke-width="1" fill="none">
          <path d="M400 140v380M270 330h260M150 250v270M650 250v270" />
        </g>
        <!-- Échiquier -->
        <path d="M250 560L550 560L1050 900L-250 900Z" fill="#e9dfc9" opacity=".16" />
        @for (q of quadsA; track $index) { <path [attr.d]="q" fill="#8f303a" opacity=".42" /> }
        <path d="M250 560L550 560L1050 900L-250 900Z" fill="none" stroke="#c3a46a" stroke-opacity=".6" stroke-width="2" />
        <!-- Pièces -->
        <ellipse cx="400" cy="742" rx="86" ry="13" fill="#000" opacity=".35" />
        <ellipse cx="236" cy="800" rx="64" ry="10" fill="#000" opacity=".35" />
        <ellipse cx="582" cy="796" rx="58" ry="9" fill="#000" opacity=".35" />
        <g transform="translate(304 540) scale(3)"><g class="float a"><use [attr.href]="'#' + id + 'king'" [attr.fill]="'url(#' + id + 'ivory)'" /></g></g>
        <g transform="translate(160 650) scale(2.3)"><g class="float b"><use [attr.href]="'#' + id + 'rook'" [attr.fill]="'url(#' + id + 'wine)'" /></g></g>
        <g transform="translate(520 650) scale(2.2)"><g class="float c"><use [attr.href]="'#' + id + 'pawn'" [attr.fill]="'url(#' + id + 'ivory)'" /></g></g>
        <!-- Poussière dorée -->
        @for (p of particles; track $index) {
          <circle class="dust" [attr.cx]="p[0]" [attr.cy]="p[1]" [attr.r]="p[2]" fill="#e9dfc9" [style.--d]="p[3] + 's'" [style.--x]="p[4] + 'px'" />
        }
      } @else {
        <circle cx="240" cy="120" r="150" [attr.fill]="'url(#' + id + 'glow)'" class="breathe" />
        <path d="M140 130L340 130L520 300L-40 300Z" fill="#e9dfc9" opacity=".16" />
        @for (q of quadsB; track $index) { <path [attr.d]="q" fill="#8f303a" opacity=".45" /> }
        <path d="M140 130L340 130L520 300L-40 300Z" fill="none" stroke="#c3a46a" stroke-opacity=".6" stroke-width="1.5" />
        <ellipse cx="240" cy="218" rx="46" ry="7" fill="#000" opacity=".35" />
        <ellipse cx="128" cy="258" rx="32" ry="5" fill="#000" opacity=".3" />
        <ellipse cx="356" cy="252" rx="30" ry="5" fill="#000" opacity=".3" />
        <g transform="translate(176 62) scale(2.1)"><g class="float a"><use [attr.href]="'#' + id + 'king'" [attr.fill]="'url(#' + id + 'ivory)'" /></g></g>
        <g transform="translate(92 150) scale(1.5)"><g class="float b"><use [attr.href]="'#' + id + 'rook'" [attr.fill]="'url(#' + id + 'wine)'" /></g></g>
        <g transform="translate(322 148) scale(1.5)"><g class="float c"><use [attr.href]="'#' + id + 'pawn'" [attr.fill]="'url(#' + id + 'ivory)'" /></g></g>
        @for (p of sparks; track $index) {
          <path class="spark" [attr.d]="'M' + p[0] + ' ' + (p[1] - p[2]) + 'l' + (p[2] * .3) + ' ' + (p[2] * .7) + ' ' + (p[2] * .7) + ' ' + (p[2] * .3) + ' ' + (-p[2] * .7) + ' ' + (p[2] * .3) + ' ' + (-p[2] * .3) + ' ' + (p[2] * .7) + ' ' + (-p[2] * .3) + ' ' + (-p[2] * .7) + ' ' + (-p[2] * .7) + ' ' + (-p[2] * .3) + ' ' + (p[2] * .7) + ' ' + (-p[2] * .3) + 'z'"
            fill="#e9dfc9" [style.--d]="p[3] + 's'" />
        }
      }
    </svg>
  `,
  styles: `
    :host { display: block; position: relative; overflow: hidden; background: #0c1512; }
    .sc { display: block; width: 100%; height: 100%; }
    .float { animation: sc-float 6s ease-in-out infinite; transform-box: fill-box; }
    .float.b { animation-duration: 7.5s; animation-delay: -2s; }
    .float.c { animation-duration: 5.2s; animation-delay: -3.4s; }
    .rays polygon { animation: sc-breathe 7s ease-in-out infinite; }
    .rays polygon:nth-child(2) { animation-delay: -2s; } .rays polygon:nth-child(3) { animation-delay: -4s; }
    .breathe { animation: sc-breathe 5s ease-in-out infinite; }
    .dust { opacity: .0; animation: sc-dust var(--d, 12s) ease-in-out infinite; }
    .spark { animation: sc-twinkle var(--d, 3s) ease-in-out infinite; transform-box: fill-box; transform-origin: center; }
    @keyframes sc-float { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-9px); } }
    @keyframes sc-breathe { 0%, 100% { opacity: .55; } 50% { opacity: 1; } }
    @keyframes sc-dust { 0%, 100% { opacity: 0; transform: translate(0, 0); } 30% { opacity: .55; } 70% { opacity: .35; transform: translate(var(--x, 12px), -46px); } }
    @keyframes sc-twinkle { 0%, 100% { opacity: .15; transform: scale(.6); } 50% { opacity: .9; transform: scale(1); } }
  `,
})
export class SceneComponent {
  readonly name = input<SceneName>('academy');
  readonly id = `sc${++uid}`;

  readonly quadsA = boardQuads([250, 560], [550, 560], [-250, 900], [1050, 900]);
  readonly quadsB = boardQuads([140, 130], [340, 130], [-40, 300], [520, 300]);
  readonly shelfL = books(2, 90, 60, 7, 66, 7);
  readonly shelfR = books(738, 90, 60, 7, 66, 19);
  readonly particles: [number, number, number, number, number][] = [
    [120, 420, 2.2, 11, 14], [260, 480, 1.6, 14, -10], [330, 380, 2.6, 9, 18], [420, 460, 1.8, 13, -16], [480, 360, 2.4, 10, 12],
    [560, 470, 1.6, 15, -8], [640, 400, 2.2, 12, 16], [700, 450, 1.8, 9, -12], [200, 330, 1.5, 16, 10], [380, 300, 2, 11, -14], [600, 320, 1.7, 13, 9], [90, 520, 1.5, 10, 8],
  ];
  readonly sparks: [number, number, number, number][] = [[60, 60, 9, 3], [410, 50, 11, 4.2], [440, 160, 7, 3.6], [30, 170, 7, 5], [250, 30, 8, 3.2]];
  readonly isAcademy = computed(() => this.name() === 'academy');
}

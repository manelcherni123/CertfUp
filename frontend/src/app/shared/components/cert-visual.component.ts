import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';

import { domainIcon, hashString } from '../../core/utils/format';

/**
 * Visuel original d'une certification : motif propre au domaine, couleur du
 * domaine, monogramme TEXTE du fournisseur (aucun logo officiel reproduit) et
 * variations déterministes dérivées du code → chaque carte est différente.
 */
@Component({
  selector: 'app-cert-visual',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { '[class]': '"cv cv--" + size()', '[style.--dc]': 'color()', 'role': 'img', '[attr.aria-label]': 'aria()' },
  template: `
    <svg class="cv__bg" viewBox="0 0 320 150" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
      <defs>
        <linearGradient [attr.id]="gid()" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" class="s0" />
          <stop offset="1" class="s1" />
        </linearGradient>
        <radialGradient [attr.id]="gid() + 'g'" cx="0.85" cy="0.1" r="0.7">
          <stop offset="0" class="glow" />
          <stop offset="1" stop-opacity="0" class="glow" />
        </radialGradient>
      </defs>
      <rect width="320" height="150" [attr.fill]="'url(#' + gid() + ')'" />
      <rect width="320" height="150" [attr.fill]="'url(#' + gid() + 'g)'" />
      <g class="cv__pattern" [attr.transform]="'translate(' + dx() + ' ' + dy() + ')'">
        @switch (domain()) {
          @case ('cloud') {
            <path d="M190 120a26 26 0 0 1 4-52 34 34 0 0 1 64-6 24 24 0 1 1 10 58z" />
            <path d="M228 150a18 18 0 0 1 3-36 24 24 0 0 1 45-4 17 17 0 1 1 7 40z" opacity=".6" />
            <circle cx="150" cy="34" r="10" /><circle cx="300" cy="30" r="6" />
          }
          @case ('ia_data') {
            @for (n of nodes; track $index) { <circle [attr.cx]="n[0]" [attr.cy]="n[1]" r="4.5" class="fill" /> }
            <path d="M170 30L210 62L250 28L290 60M170 30L210 110M210 62L250 96L290 60M250 28L250 96M210 110L250 96L290 124" />
          }
          @case ('securite') {
            <path d="M238 22l42 15v32c0 30-20 48-42 58-22-10-42-28-42-58V37z" />
            <path d="M222 74l11 11 22-24" class="thick" />
            @for (h of hexes; track $index) { <path [attr.d]="hex(h[0], h[1])" opacity=".45" /> }
          }
          @case ('reseaux') {
            <path d="M160 40L212 70L270 34L300 90L232 118L212 70M232 118L180 108L160 40M270 34L300 90" />
            @for (n of netNodes; track $index) { <circle [attr.cx]="n[0]" [attr.cy]="n[1]" r="7" class="ring" /> }
          }
          @case ('developpement') {
            <path d="M196 46l-26 30 26 30M262 46l26 30-26 30M240 38l-22 76" class="thick" />
            <rect x="150" y="124" width="70" height="6" rx="3" class="fill" opacity=".5" />
            <rect x="228" y="124" width="40" height="6" rx="3" class="fill" opacity=".35" />
          }
          @case ('devops') {
            <path d="M196 76c0-18 14-30 30-30 26 0 34 60 60 60 16 0 30-12 30-30s-14-30-30-30c-26 0-34 60-60 60-16 0-30-12-30-30z" class="thick" />
            <path d="M286 40l8 6-8 6" class="thick" />
          }
          @case ('bases_de_donnees') {
            <ellipse cx="240" cy="40" rx="42" ry="12" />
            <path d="M198 40v28c0 7 19 12 42 12s42-5 42-12V40M198 68v28c0 7 19 12 42 12s42-5 42-12V68M198 96v20c0 7 19 12 42 12s42-5 42-12V96" />
          }
          @case ('administration_systeme') {
            <rect x="176" y="28" width="128" height="94" rx="10" />
            <path d="M176 46h128" /><circle cx="188" cy="37" r="3" class="fill" /><circle cx="198" cy="37" r="3" class="fill" />
            <path d="M190 66l12 10-12 10M210 90h30" class="thick" />
          }
          @case ('gouvernance') {
            @for (y of [36, 66, 96]; track y) {
              <rect [attr.x]="196" [attr.y]="y" width="18" height="18" rx="4" />
              <path [attr.d]="'M200 ' + (y + 9) + 'l4 4 7-8'" class="thick" />
              <rect x="224" [attr.y]="y + 6" [attr.width]="60 - (y % 20)" height="6" rx="3" class="fill" opacity=".5" />
            }
          }
          @case ('gestion_projet') {
            @for (col of [0, 1, 2]; track col) {
              <rect [attr.x]="182 + col * 42" y="28" width="34" height="98" rx="6" opacity=".55" />
              @for (r of [0, 1, 2]; track r) {
                @if (r <= 2 - col) {<rect [attr.x]="186 + col * 42" [attr.y]="38 + r * 28" width="26" height="20" rx="4" class="fill" opacity=".45" />}
              }
            }
          }
          @case ('stockage') {
            @for (i of [0, 1, 2, 3]; track i) {
              <rect x="196" [attr.y]="28 + i * 26" width="96" height="18" rx="5" />
              <circle cx="280" [attr.cy]="37 + i * 26" r="3" class="fill" />
            }
          }
          @case ('telecom') {
            <path d="M240 128l14-62 14 62M246 100h16" class="thick" />
            <circle cx="254" cy="58" r="5" class="fill" />
            <path d="M234 40a28 28 0 0 0 0 36M274 40a28 28 0 0 1 0 36M222 28a46 46 0 0 0 0 60M286 28a46 46 0 0 1 0 60" />
          }
          @default {
            <circle cx="240" cy="70" r="40" /><circle cx="240" cy="70" r="24" />
          }
        }
      </g>
    </svg>
    <div class="cv__overlay">
      <span class="cv__mono" [attr.title]="provider()">{{ monogram() }}</span>
      @if (size() !== 'mini') {
        <span class="cv__icon material-symbols-rounded" aria-hidden="true">{{ icon() }}</span>
        <span class="cv__code">{{ code() }}</span>
      }
    </div>
  `,
  styles: `
    :host { position: relative; display: block; overflow: hidden; isolation: isolate; color: #fff;
      border-radius: inherit; background: var(--dc); }
    :host(.cv--card) { aspect-ratio: 32 / 13; }
    :host(.cv--banner) { aspect-ratio: auto; height: 100%; min-height: 180px; }
    :host(.cv--mini) { width: 48px; height: 48px; border-radius: var(--r-sm); flex: none; }
    .cv__bg { position: absolute; inset: 0; width: 100%; height: 100%; }
    .s0 { stop-color: var(--dc); }
    .s1 { stop-color: color-mix(in srgb, var(--dc) 62%, #142b25); }
    .glow { stop-color: #ffffff; stop-opacity: .22; }
    .cv__pattern { fill: none; stroke: #fff; stroke-width: 2.2; stroke-linecap: round; stroke-linejoin: round; opacity: .34; }
    .cv__pattern .fill { fill: #fff; stroke: none; }
    .cv__pattern .thick { stroke-width: 5; }
    .cv__pattern .ring { fill: color-mix(in srgb, var(--dc) 70%, #142b25); }
    :host(.cv--mini) .cv__pattern { opacity: .25; }
    .cv__overlay { position: absolute; inset: 0; padding: 12px 14px; display: flex; flex-direction: column;
      justify-content: space-between; align-items: flex-start; }
    .cv__mono { font-family: var(--font-display); font-weight: 700; font-size: 12px; letter-spacing: .02em;
      min-width: 36px; height: 36px; padding: 0 6px; border-radius: 999px; display: grid; place-items: center; color: #f4eee0;
      background: radial-gradient(circle at 30% 25%, rgba(255,255,255,.3), rgba(20,43,37,.6));
      border: 1.5px solid #c3a46a; box-shadow: 0 0 0 3px rgba(195,164,106,.25), 0 4px 10px rgba(0,0,0,.25); }
    :host::after { content: ''; position: absolute; inset: 0; pointer-events: none; transform: translateX(-120%);
      background: linear-gradient(115deg, transparent 40%, rgba(255,255,255,.24) 50%, transparent 60%); transition: transform 800ms var(--ease); }
    :host-context(.cc:hover)::after { transform: translateX(120%); }
    :host(.cv--mini) .cv__overlay { padding: 0; align-items: center; justify-content: center; }
    :host(.cv--mini) .cv__mono { background: none; border: 0; box-shadow: none; min-width: 0; height: auto; font-size: 14px; padding: 0; }
    .cv__icon { position: absolute; right: 14px; top: 12px; font-size: 22px; opacity: .9; }
    .cv__code { font-family: var(--font-display); font-weight: 700; font-size: 18px; letter-spacing: -.01em;
      text-shadow: 0 1px 8px rgba(0,0,0,.18); }
    :host(.cv--banner) .cv__code { font-size: 28px; }
    :host(.cv--banner) .cv__overlay { padding: 20px 24px; }
    :host(.cv--banner) .cv__mono { font-size: 15px; min-width: 46px; height: 46px; }
  `,
})
export class CertVisualComponent {
  readonly domain = input.required<string>();
  readonly provider = input.required<string>();
  readonly code = input<string>('');
  readonly size = input<'card' | 'banner' | 'mini'>('card');

  readonly nodes = [[170, 30], [210, 62], [250, 28], [290, 60], [210, 110], [250, 96], [290, 124]];
  readonly hexes = [[160, 30], [160, 70], [176, 50], [176, 90], [300, 110], [290, 128]];
  readonly netNodes = [[160, 40], [212, 70], [270, 34], [300, 90], [232, 118], [180, 108]];

  private seed = computed(() => hashString(`${this.code()}|${this.provider()}`));
  readonly gid = computed(() => `cv${this.seed().toString(36)}`);
  readonly dx = computed(() => -(this.seed() % 60));
  readonly dy = computed(() => ((this.seed() >> 6) % 16) - 8);
  readonly icon = computed(() => domainIcon(this.domain()));
  readonly color = computed(() => `var(--d-${this.domain()}, var(--c-royal))`);
  readonly aria = computed(() => `Visuel ${this.code()} — ${this.provider()}`);

  readonly monogram = computed(() => {
    const raw = this.provider().replace(/\(.*?\)/g, '').trim();
    const known: Record<string, string> = {
      'Amazon Web Services': 'AWS', 'Microsoft ITS': 'ITS', 'Linux Professional Institute': 'LPI',
      'Linux Foundation': 'LF', 'Palo Alto Networks': 'PAN', 'Google Developers': 'GD', 'EC-Council': 'EC',
      'IIB Council': 'IIB', 'Offensive Security': 'OS', 'Python Institute': 'PI', 'Red Hat': 'RH',
      Microsoft: 'MS', Huawei: 'HW', Oracle: 'OR', Juniper: 'JN', Fortinet: 'FT', Cisco: 'CS', Tekonsult: 'TK',
    };
    if (known[raw]) return known[raw];
    const words = raw.split(/[\s.\-]+/).filter(Boolean);
    if (words.length > 1) return words.slice(0, 3).map((w) => w[0]).join('').toUpperCase();
    return raw.slice(0, 2).toUpperCase();
  });

  hex(x: number, y: number): string {
    const r = 12;
    const pts = Array.from({ length: 6 }, (_, i) => {
      const a = (Math.PI / 3) * i + Math.PI / 6;
      return `${(x + r * Math.cos(a)).toFixed(1)},${(y + r * Math.sin(a)).toFixed(1)}`;
    });
    return `M${pts.join('L')}Z`;
  }
}

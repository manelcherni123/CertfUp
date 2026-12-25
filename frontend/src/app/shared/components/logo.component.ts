import { ChangeDetectionStrategy, Component, input } from '@angular/core';

/** Logo original Certi-Up : un « C » ouvert qui encadre un pion d'échecs (la stratégie qui progresse). */
@Component({
  selector: 'app-logo',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <svg viewBox="0 0 64 64" class="mark" aria-hidden="true">
      <rect width="64" height="64" rx="14" fill="#142B25" />
      <rect x="2.5" y="2.5" width="59" height="59" rx="12" fill="none" stroke="#C3A46A" stroke-opacity=".55" stroke-width="1.2" />
      <path d="M48.9 17.9A22 22 0 1 0 48.9 46.1" fill="none" stroke="#C3A46A" stroke-width="3.4" stroke-linecap="round" />
      <g transform="translate(32 32) scale(.8) translate(-32 -34)"><g class="pawn" fill="#E9DFC9">
        <circle cx="32" cy="24" r="5.5" />
        <rect x="25" y="30" width="14" height="3.4" rx="1.7" />
        <path d="M27 33.4Q28 41 24 47h16q-4-6-3-13.6z" />
        <rect x="21" y="47" width="22" height="4.5" rx="2.2" />
      </g></g>
    </svg>
    @if (wordmark()) { <span class="word">Certi<span class="dash">-</span>Up</span> }
  `,
  styles: `
    :host { display: inline-flex; align-items: center; gap: 10px; }
    .mark { width: var(--logo-size, 36px); height: var(--logo-size, 36px); flex: none; filter: drop-shadow(0 2px 6px rgba(20, 43, 37, .25)); }
    .word { font-family: var(--font-display); font-weight: 700; font-size: var(--logo-text, 1.3rem); letter-spacing: -0.01em; color: var(--logo-ink, var(--text-title)); }
    .pawn { transition: transform 360ms cubic-bezier(.3,1.6,.5,1); transform-box: fill-box; transform-origin: bottom center; }
    :host(:hover) .pawn { transform: translateY(-5px) rotate(-6deg); }
    .dash { color: var(--logo-accent, var(--c-teal)); }
  `,
})
export class LogoComponent {
  readonly wordmark = input(true);
}

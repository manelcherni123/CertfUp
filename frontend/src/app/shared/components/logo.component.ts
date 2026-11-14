import { ChangeDetectionStrategy, Component, input } from '@angular/core';

/** Original Certi-Up logo: an open "C" with a rising check mark. */
@Component({
  selector: 'app-logo',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <svg viewBox="0 0 64 64" class="mark" aria-hidden="true">
      <defs><linearGradient id="cuLogo" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stop-color="#2F54EB" /><stop offset="1" stop-color="#7C5CFF" /></linearGradient></defs>
      <rect width="64" height="64" rx="16" fill="url(#cuLogo)" />
      <path d="M41 22.5a13 13 0 1 0 0 19" fill="none" stroke="#fff" stroke-width="6" stroke-linecap="round" />
      <path d="M36 32l5 5 10-12" fill="none" stroke="#5EEAD4" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round" />
    </svg>
    @if (wordmark()) { <span class="word">Certi<span class="dash">-</span>Up</span> }
  `,
  styles: `
    :host { display: inline-flex; align-items: center; gap: 10px; }
    .mark { width: var(--logo-size, 36px); height: var(--logo-size, 36px); flex: none; }
    .word { font-family: var(--font-display); font-weight: 800; font-size: var(--logo-text, 1.3rem); letter-spacing: -0.03em; color: var(--text-title); }
    .dash { color: var(--c-teal); }
  `,
})
export class LogoComponent {
  readonly wordmark = input(true);
}

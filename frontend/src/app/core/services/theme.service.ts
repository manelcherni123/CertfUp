import { DOCUMENT } from '@angular/common';
import { Injectable, inject, signal } from '@angular/core';

export type Theme = 'light' | 'dark';
const KEY = 'certiup_theme';

/** Light/Dark theme. The explicit choice is persisted (survives refresh,
 *  navigation, logout and re-login); without a choice the system theme is used. */
@Injectable({ providedIn: 'root' })
export class ThemeService {
  private doc = inject(DOCUMENT);
  readonly theme = signal<Theme>(this.initial());

  private initial(): Theme {
    const attr = this.doc.documentElement.getAttribute('data-theme');
    if (attr === 'light' || attr === 'dark') return attr;
    return this.doc.defaultView?.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }

  constructor() {
    this.apply(this.theme(), false);
    const media = this.doc.defaultView?.matchMedia?.('(prefers-color-scheme: dark)');
    media?.addEventListener?.('change', (e) => {
      if (!this.stored()) this.apply(e.matches ? 'dark' : 'light', true);
    });
  }

  private stored(): Theme | null {
    try {
      const v = localStorage.getItem(KEY);
      return v === 'light' || v === 'dark' ? v : null;
    } catch { return null; }
  }

  toggle(): void { this.set(this.theme() === 'dark' ? 'light' : 'dark'); }

  set(theme: Theme): void {
    try { localStorage.setItem(KEY, theme); } catch { /* ignore */ }
    this.apply(theme, true);
  }

  private apply(theme: Theme, animate: boolean): void {
    const root = this.doc.documentElement;
    if (animate) {
      root.classList.add('theme-transition');
      setTimeout(() => root.classList.remove('theme-transition'), 360);
    }
    root.setAttribute('data-theme', theme);
    this.doc.querySelector('meta[name="theme-color"]')?.setAttribute('content', theme === 'dark' ? '#0A1428' : '#2F54EB');
    this.theme.set(theme);
  }
}

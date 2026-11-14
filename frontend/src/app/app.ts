import { Component, inject, signal } from '@angular/core';
import { NavigationEnd, Router, RouterOutlet } from '@angular/router';
import { filter } from 'rxjs';

import { NavbarComponent } from './layout/navbar/navbar.component';

/** Pages affichées en plein écran (sans navbar ni conteneur centré). */
const FULLSCREEN_ROUTES = ['/login', '/register'];

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, NavbarComponent],
  styleUrl: './app.scss',
  templateUrl: './app.html',
})
export class App {
  private readonly router = inject(Router);
  readonly fullscreen = signal(false);

  constructor() {
    this.router.events
      .pipe(filter((e): e is NavigationEnd => e instanceof NavigationEnd))
      .subscribe((e) =>
        this.fullscreen.set(FULLSCREEN_ROUTES.some((r) => e.urlAfterRedirects.startsWith(r)))
      );
  }
}

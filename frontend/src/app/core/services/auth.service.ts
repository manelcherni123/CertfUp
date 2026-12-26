import { HttpClient } from '@angular/common/http';
import { Injectable, computed, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { Observable, catchError, map, of, tap } from 'rxjs';

import { environment } from '../../../environments/environment';
import { LoginResponse, User } from '../models/models';

/**
 * Stratégie de jetons (documentée dans le README) :
 * - access (30 min) et refresh (7 j, rotation + liste noire) renvoyés par l'API ;
 * - stockés dans localStorage (clés certiup_*) pour survivre à l'actualisation ;
 * - l'intercepteur ajoute « Authorization: Bearer » et, sur 401, rafraîchit une
 *   seule fois (requêtes concurrentes mises en file) puis rejoue la requête ;
 * - la déconnexion révoque le refresh côté serveur puis efface la session.
 * Le choix du thème est stocké sous une autre clé : il survit à la déconnexion.
 */
const ACCESS_KEY = 'certiup_access';
const REFRESH_KEY = 'certiup_refresh';
const USER_KEY = 'certiup_user';

function read(key: string): string | null {
  try { return localStorage.getItem(key); } catch { return null; }
}
function write(key: string, value: string | null): void {
  try { value === null ? localStorage.removeItem(key) : localStorage.setItem(key, value); } catch { /* storage unavailable */ }
}

@Injectable({ providedIn: 'root' })
export class AuthService {
  private http = inject(HttpClient);
  private router = inject(Router);
  private base = `${environment.apiUrl}/auth`;

  readonly currentUser = signal<User | null>(this.readStoredUser());
  private readonly accessTokenSignal = signal<string | null>(read(ACCESS_KEY));
  readonly isAuthenticated = computed(() => !!this.accessTokenSignal());
  readonly isAdmin = computed(() => this.currentUser()?.role === 'admin');
  readonly isStudent = computed(() => this.currentUser()?.role === 'student');

  private readStoredUser(): User | null {
    try {
      const raw = read(USER_KEY);
      if (!raw || raw === 'undefined' || raw === 'null') return null;
      const parsed = JSON.parse(raw) as User | null;
      return parsed && typeof parsed === 'object' ? parsed : null;
    } catch {
      return null;
    }
  }

  accessToken(): string | null { return this.accessTokenSignal(); }
  refreshTokenRaw(): string | null { return read(REFRESH_KEY); }

  homeUrl(): string { return this.isAdmin() ? '/admin' : '/tableau-de-bord'; }

  /** Rebuilds the user from the API at start-up (always fresh profile). */
  hydrate(): Observable<void> {
    if (!this.accessToken()) return of(void 0);
    return this.http.get<User>(`${this.base}/me/`).pipe(
      tap((user) => this.setUser(user)),
      map(() => void 0),
      catchError(() => {
        if (!this.currentUser()) this.clearSession();
        return of(void 0);
      })
    );
  }

  login(email: string, password: string): Observable<LoginResponse> {
    return this.http.post<LoginResponse>(`${this.base}/login/`, { email, password }).pipe(
      tap((data) => this.persistSession(data))
    );
  }

  register(payload: { email: string; password: string; password_confirm: string; first_name: string; last_name: string }): Observable<LoginResponse> {
    return this.http.post<LoginResponse>(`${this.base}/register/`, payload).pipe(
      tap((data) => this.persistSession(data))
    );
  }

  refreshTokens(): Observable<LoginResponse> {
    return this.http.post<LoginResponse>(`${this.base}/refresh/`, { refresh: this.refreshTokenRaw() }).pipe(
      tap((data) => this.persistSession(data))
    );
  }

  me(): Observable<User> {
    return this.http.get<User>(`${this.base}/me/`).pipe(tap((u) => this.setUser(u)));
  }

  updateProfile(payload: Partial<User>): Observable<User> {
    return this.http.patch<User>(`${this.base}/me/`, payload).pipe(tap((user) => this.setUser(user)));
  }

  changePassword(payload: { old_password: string; new_password: string; new_password_confirm: string }): Observable<void> {
    return this.http.post<void>(`${this.base}/change-password/`, payload);
  }

  logout(): void {
    const refresh = this.refreshTokenRaw();
    if (refresh) {
      this.http.post<void>(`${this.base}/logout/`, { refresh }).subscribe({ error: () => undefined });
    }
    this.clearSession();
    this.router.navigate(['/connexion']);
  }

  clearSession(): void {
    write(ACCESS_KEY, null);
    write(REFRESH_KEY, null);
    write(USER_KEY, null);
    this.accessTokenSignal.set(null);
    this.currentUser.set(null);
  }

  private setUser(user: User): void {
    write(USER_KEY, JSON.stringify(user));
    this.currentUser.set(user);
  }

  private persistSession(data: LoginResponse): void {
    write(ACCESS_KEY, data.access);
    this.accessTokenSignal.set(data.access);
    if (data.refresh) write(REFRESH_KEY, data.refresh);
    if (data.user) this.setUser(data.user);
  }
}

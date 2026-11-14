import { HttpClient } from '@angular/common/http';
import { Injectable, signal } from '@angular/core';
import { Observable, catchError, map, of, tap } from 'rxjs';

import { environment } from '../../environments/environment';
import {
  ChangePasswordPayload,
  LoginResponse,
  ProfilePayload,
  User,
} from '../interfaces';

const ACCESS_KEY = 'certiup_access';
const REFRESH_KEY = 'certiup_refresh';
const USER_KEY = 'certiup_user';

@Injectable({ providedIn: 'root' })
export class AuthService {
  readonly currentUser = signal<User | null>(this.readStoredUser());
  // Reactive mirror of the stored access token so the navbar (and any other
  // template) recomputes immediately on login / logout / refresh instead of
  // waiting for the next change-detection cycle.
  private readonly accessTokenSignal = signal<string | null>(
    localStorage.getItem(ACCESS_KEY)
  );

  private base = `${environment.apiUrl}/auth`;

  constructor(private http: HttpClient) {}

  private readStoredUser(): User | null {
    try {
      const raw = localStorage.getItem(USER_KEY);
      if (!raw || raw === 'undefined' || raw === 'null') return null;
      const parsed = JSON.parse(raw) as User | null;
      return parsed && typeof parsed === 'object' ? parsed : null;
    } catch {
      return null;
    }
  }

  accessToken(): string | null {
    return this.accessTokenSignal();
  }

  refreshTokenRaw(): string | null {
    return localStorage.getItem(REFRESH_KEY);
  }

  isAuthenticated(): boolean {
    return !!this.accessTokenSignal();
  }

  isAdmin(): boolean {
    return this.currentUser()?.role === 'admin';
  }

  /**
   * Rebuilds the user from the API on application start when a token exists
   * but the stored profile is missing (e.g. after an old auto-refresh).
   */
  hydrate(): Observable<void> {
    if (!this.accessToken() || this.currentUser()) {
      return of(void 0);
    }
    return this.http.get<User>(`${this.base}/me/`).pipe(
      tap((user) => {
        localStorage.setItem(USER_KEY, JSON.stringify(user));
        this.currentUser.set(user);
      }),
      map(() => void 0),
      catchError(() => {
        this.clearSession();
        return of(void 0);
      })
    );
  }

  login(email: string, password: string): Observable<LoginResponse> {
    return this.http
      .post<LoginResponse>(`${this.base}/login/`, { email, password })
      .pipe(tap((data) => this.persistSession(data)));
  }

  register(payload: {
    email: string;
    password: string;
    password_confirm: string;
    first_name: string;
    last_name: string;
    niveau_etude: string;
    filiere: string;
    centres_interet: string[];
    objectifs_carriere?: string;
  }): Observable<User> {
    return this.http.post<User>(`${this.base}/register/`, payload);
  }

  refreshTokens(): Observable<LoginResponse> {
    const refresh = this.refreshTokenRaw();
    return this.http
      .post<LoginResponse>(`${this.base}/refresh/`, { refresh })
      .pipe(tap((data) => this.persistSession(data)));
  }

  /** Updates the connected user's profile and refreshes the stored session. */
  updateProfile(payload: ProfilePayload): Observable<User> {
    return this.http.patch<User>(`${this.base}/me/`, payload).pipe(
      tap((user) => {
        localStorage.setItem(USER_KEY, JSON.stringify(user));
        this.currentUser.set(user);
      })
    );
  }

  changePassword(payload: ChangePasswordPayload): Observable<void> {
    return this.http.post<void>(`${this.base}/change-password/`, payload);
  }

  logout(): void {
    const refresh = this.refreshTokenRaw();
    if (refresh) {
      this.http.post<void>(`${this.base}/logout/`, { refresh }).subscribe({
        error: () => undefined,
      });
    }
    this.clearSession();
  }

  clearSession(): void {
    localStorage.removeItem(ACCESS_KEY);
    localStorage.removeItem(REFRESH_KEY);
    localStorage.removeItem(USER_KEY);
    this.accessTokenSignal.set(null);
    this.currentUser.set(null);
  }

  private persistSession(data: LoginResponse): void {
    localStorage.setItem(ACCESS_KEY, data.access);
    this.accessTokenSignal.set(data.access);
    if (data.refresh) {
      localStorage.setItem(REFRESH_KEY, data.refresh);
    }
    // A refresh response may omit the user; keep the previously stored one.
    if (data.user) {
      localStorage.setItem(USER_KEY, JSON.stringify(data.user));
      this.currentUser.set(data.user);
    }
  }
}
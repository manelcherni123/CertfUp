import { HttpClient } from '@angular/common/http';
import { Injectable, signal } from '@angular/core';
import { Observable, tap } from 'rxjs';

import { environment } from '../../environments/environment';
import { LoginResponse, User } from '../interfaces';

const ACCESS_KEY = 'certiup_access';
const REFRESH_KEY = 'certiup_refresh';
const USER_KEY = 'certiup_user';

@Injectable({ providedIn: 'root' })
export class AuthService {
  readonly currentUser = signal<User | null>(this.readStoredUser());

  private base = `${environment.apiUrl}/auth`;

  constructor(private http: HttpClient) {}

  private readStoredUser(): User | null {
    try {
      const raw = localStorage.getItem(USER_KEY);
      return raw ? (JSON.parse(raw) as User) : null;
    } catch {
      return null;
    }
  }

  accessToken(): string | null {
    return localStorage.getItem(ACCESS_KEY);
  }

  refreshTokenRaw(): string | null {
    return localStorage.getItem(REFRESH_KEY);
  }

  isAuthenticated(): boolean {
    return !!this.accessToken();
  }

  isAdmin(): boolean {
    return this.currentUser()?.role === 'admin';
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

  logout(): void {
    const refresh = this.refreshTokenRaw();
    if (refresh) {
      this.http.post<void>(`${this.base}/logout/`, { refresh }).subscribe({
        error: () => undefined,
      });
    }
    localStorage.removeItem(ACCESS_KEY);
    localStorage.removeItem(REFRESH_KEY);
    localStorage.removeItem(USER_KEY);
    this.currentUser.set(null);
  }

  private persistSession(data: LoginResponse): void {
    localStorage.setItem(ACCESS_KEY, data.access);
    localStorage.setItem(REFRESH_KEY, data.refresh);
    localStorage.setItem(USER_KEY, JSON.stringify(data.user));
    this.currentUser.set(data.user);
  }
}
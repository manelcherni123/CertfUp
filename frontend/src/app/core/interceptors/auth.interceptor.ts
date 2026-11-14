import { HttpErrorResponse, HttpEvent, HttpHandlerFn, HttpRequest } from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { Observable, catchError, finalize, shareReplay, switchMap, throwError } from 'rxjs';

import { AuthService } from '../services/auth.service';

let refreshInFlight: Observable<unknown> | null = null;
const AUTH_ENDPOINTS = ['/auth/login/', '/auth/refresh/', '/auth/register/'];

/** Adds the JWT and transparently refreshes it once on 401. */
export function authInterceptor(req: HttpRequest<unknown>, next: HttpHandlerFn): Observable<HttpEvent<unknown>> {
  const auth = inject(AuthService);
  const router = inject(Router);
  const isAuthEndpoint = AUTH_ENDPOINTS.some((path) => req.url.includes(path));
  const token = auth.accessToken();
  const request = token && !isAuthEndpoint ? req.clone({ setHeaders: { Authorization: `Bearer ${token}` } }) : req;

  return next(request).pipe(
    catchError((err: HttpErrorResponse) => {
      if (err?.status !== 401 || isAuthEndpoint || !auth.refreshTokenRaw()) {
        if (err?.status === 401 && !isAuthEndpoint) {
          auth.clearSession();
          router.navigate(['/connexion'], { queryParams: { expire: 1 } });
        }
        return throwError(() => err);
      }
      if (!refreshInFlight) {
        refreshInFlight = auth.refreshTokens().pipe(
          finalize(() => (refreshInFlight = null)),
          shareReplay({ refCount: true, bufferSize: 1 })
        );
      }
      return refreshInFlight.pipe(
        switchMap(() => next(request.clone({ setHeaders: { Authorization: `Bearer ${auth.accessToken() ?? ''}` } }))),
        catchError((refreshErr) => {
          auth.clearSession();
          router.navigate(['/connexion'], { queryParams: { expire: 1 } });
          return throwError(() => refreshErr);
        })
      );
    })
  );
}

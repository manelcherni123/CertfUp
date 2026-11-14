import {
  HttpEvent,
  HttpHandlerFn,
  HttpInterceptorFn,
  HttpRequest,
} from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { Observable, catchError, finalize, shareReplay, switchMap, throwError } from 'rxjs';

import { AuthService } from '../services/auth.service';

let refreshInFlight: Observable<unknown> | null = null;

const AUTH_ENDPOINTS = ['/auth/login/', '/auth/refresh/', '/auth/register/'];

export function authInterceptor(req: HttpRequest<unknown>, next: HttpHandlerFn): Observable<HttpEvent<unknown>> {
  const auth = inject(AuthService);
  const router = inject(Router);

  const isAuthEndpoint = AUTH_ENDPOINTS.some((path) => req.url.includes(path));

  const token = auth.accessToken();
  let request = req;
  if (token) {
    request = req.clone({
      setHeaders: { Authorization: `Bearer ${token}` },
    });
  }

  return next(request).pipe(
    catchError((err) => {
      if (err?.status !== 401 || isAuthEndpoint || !auth.refreshTokenRaw()) {
        return throwError(() => err);
      }
      if (!refreshInFlight) {
        refreshInFlight = auth.refreshTokens().pipe(
          finalize(() => {
            refreshInFlight = null;
          }),
          shareReplay({ refCount: true, bufferSize: 1 })
        );
      }
      return refreshInFlight.pipe(
        switchMap(() => {
          const newToken = auth.accessToken();
          const retry = request.clone({
            setHeaders: { Authorization: `Bearer ${newToken ?? ''}` },
          });
          return next(retry);
        }),
        catchError((refreshErr) => {
          auth.clearSession();
          router.navigate(['/login']);
          return throwError(() => refreshErr);
        })
      );
    })
  );
}

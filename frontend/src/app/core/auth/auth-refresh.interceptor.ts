import {
  HttpBackend,
  HttpClient,
  HttpErrorResponse,
  HttpInterceptorFn,
  HttpRequest,
} from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import {
  catchError,
  finalize,
  Observable,
  shareReplay,
  switchMap,
  tap,
  throwError,
} from 'rxjs';

import { API_BASE_URL } from '../api/api.config';
import { AuthService } from './auth.service';
import { TokenResponse } from './token-response';

const RETRY_HEADER = 'X-Auth-Retry';

let refreshClient: HttpClient | null = null;
let refreshInFlight$: Observable<TokenResponse> | null = null;

export const authRefreshInterceptor: HttpInterceptorFn = (req, next) => {
  const auth = inject(AuthService);
  const router = inject(Router);
  const backend = inject(HttpBackend);

  if (!refreshClient) {
    refreshClient = new HttpClient(backend);
  }

  if (shouldSkipRefresh(req)) {
    return next(req);
  }

  return next(req).pipe(
    catchError((error: unknown) => {
      if (!isUnauthorizedError(error) || req.headers.has(RETRY_HEADER)) {
        return throwError(() => error);
      }

      if (!auth.refreshToken() || !auth.tenantId()) {
        return handleRefreshFailure(auth, router, error);
      }

      return refreshSession(auth, refreshClient!).pipe(
        switchMap((tokens) =>
          next(
            req.clone({
              setHeaders: {
                Authorization: `Bearer ${tokens.access_token}`,
                [RETRY_HEADER]: '1',
              },
            }),
          ),
        ),
        catchError((refreshError: unknown) =>
          handleRefreshFailure(auth, router, refreshError),
        ),
      );
    }),
  );
};

function shouldSkipRefresh(req: HttpRequest<unknown>): boolean {
  const url = req.url;
  return (
    url.includes('/auth/login') ||
    url.includes('/auth/refresh') ||
    url.includes('/auth/logout')
  );
}

function isUnauthorizedError(error: unknown): boolean {
  if (!(error instanceof HttpErrorResponse) || error.status !== 401) {
    return false;
  }

  const detail = extractDetail(error).toLowerCase();
  return (
    detail.length === 0 ||
    detail.includes('invalid authentication credentials') ||
    detail.includes('token expired') ||
    detail.includes('expired') ||
    detail.includes('unauthorized')
  );
}

function extractDetail(error: HttpErrorResponse): string {
  const body = error.error;
  if (typeof body === 'string') {
    return body;
  }
  if (body && typeof body === 'object' && 'detail' in body) {
    const detail = (body as { detail: unknown }).detail;
    return typeof detail === 'string' ? detail : '';
  }
  return '';
}

function refreshSession(
  auth: AuthService,
  http: HttpClient,
): Observable<TokenResponse> {
  if (refreshInFlight$) {
    return refreshInFlight$;
  }

  const tenantId = auth.tenantId();
  const refreshToken = auth.refreshToken();
  if (!tenantId || !refreshToken) {
    return throwError(() => new Error('Missing refresh session'));
  }

  refreshInFlight$ = http
    .post<TokenResponse>(`${API_BASE_URL}/tenants/${tenantId}/auth/refresh`, {
      refresh_token: refreshToken,
    })
    .pipe(
      tap((tokens) => {
        auth.setSession(tenantId, tokens.access_token, tokens.refresh_token);
      }),
      finalize(() => {
        refreshInFlight$ = null;
      }),
      shareReplay({ bufferSize: 1, refCount: false }),
    );

  return refreshInFlight$;
}

function handleRefreshFailure(
  auth: AuthService,
  router: Router,
  error: unknown,
) {
  const tenantId = auth.tenantId();
  auth.clear();

  if (tenantId) {
    void router.navigate(['/t', tenantId, 'sign-in']);
  } else {
    void router.navigate(['/create-workspace']);
  }

  return throwError(() => error);
}

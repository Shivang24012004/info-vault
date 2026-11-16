import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';

import { AuthService } from '../../../core/auth/auth.service';
import { TenantContextService } from '../../../core/tenant/tenant-context.service';
import { SignInService } from '../services/sign-in.service';

@Component({
  selector: 'app-sign-in-page',
  imports: [ReactiveFormsModule, RouterLink],
  templateUrl: './sign-in.container.html',
})
export class SignInContainer {
  private readonly fb = inject(FormBuilder);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly signInService = inject(SignInService);
  private readonly authService = inject(AuthService);
  private readonly tenantContext = inject(TenantContextService);

  readonly submitting = signal(false);
  readonly errorMessage = signal<string | null>(null);
  readonly showPassword = signal(false);

  readonly tenantId =
    this.route.parent?.snapshot.paramMap.get('tenantId') ??
    this.route.snapshot.paramMap.get('tenantId') ??
    '';

  readonly form = this.fb.nonNullable.group({
    email: ['', [Validators.required, Validators.email]],
    password: ['', [Validators.required]],
  });

  constructor() {
    if (!this.tenantId) {
      void this.router.navigate(['/create-workspace']);
      return;
    }

    this.tenantContext.setTenantId(this.tenantId);

    if (
      this.authService.isAuthenticated() &&
      this.authService.tenantId() === this.tenantId
    ) {
      void this.router.navigate(['/t', this.tenantId, 'documents']);
    }
  }

  submit(): void {
    this.form.markAllAsTouched();
    if (this.form.invalid || !this.tenantId || this.submitting()) {
      return;
    }

    this.submitting.set(true);
    this.errorMessage.set(null);

    const { email, password } = this.form.getRawValue();

    this.signInService
      .login(this.tenantId, {
        email: email.trim().toLowerCase(),
        password,
      })
      .subscribe({
        next: (tokens) => {
          this.authService.setSession(
            this.tenantId,
            tokens.access_token,
            tokens.refresh_token,
          );
          this.submitting.set(false);
          void this.router.navigate(['/t', this.tenantId, 'documents']);
        },
        error: (error: unknown) => {
          this.submitting.set(false);
          this.errorMessage.set(this.toErrorMessage(error));
        },
      });
  }

  private toErrorMessage(error: unknown): string {
    if (error instanceof HttpErrorResponse) {
      if (error.status === 0) {
        return 'Could not reach the server. Check that the API is running.';
      }
      if (error.status === 404) {
        return 'Workspace unavailable. Check the workspace ID and try again.';
      }
    }
    return 'Email or password is incorrect, or this person is not in that workspace.';
  }
}

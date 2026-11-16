import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import {
  AbstractControl,
  FormBuilder,
  ReactiveFormsModule,
  ValidationErrors,
  Validators,
} from '@angular/forms';
import { Router } from '@angular/router';

import { AdminStep } from '../components/admin-step/admin-step';
import { TenantStep } from '../components/tenant-step/tenant-step';
import { CreateWorkspaceService } from '../services/create-workspace.service';
import { TenantCreatePayload } from '../types/create-workspace.types';

function jsonObjectOrEmpty(control: AbstractControl): ValidationErrors | null {
  const raw = String(control.value ?? '').trim();
  if (!raw) {
    return null;
  }

  try {
    const parsed: unknown = JSON.parse(raw);
    if (parsed === null || typeof parsed !== 'object' || Array.isArray(parsed)) {
      return { invalidJson: true };
    }
    return null;
  } catch {
    return { invalidJson: true };
  }
}

function passwordsMatch(group: AbstractControl): ValidationErrors | null {
  const password = group.get('password')?.value;
  const confirm = group.get('confirm_password')?.value;
  if (!password && !confirm) {
    return null;
  }
  return password === confirm ? null : { passwordMismatch: true };
}

@Component({
  selector: 'app-create-workspace-page',
  imports: [ReactiveFormsModule, TenantStep, AdminStep],
  templateUrl: './create-workspace.container.html',
})
export class CreateWorkspaceContainer {
  private readonly fb = inject(FormBuilder);
  private readonly createWorkspaceService = inject(CreateWorkspaceService);
  private readonly router = inject(Router);

  readonly step = signal<1 | 2>(1);
  readonly submitting = signal(false);
  readonly errorMessage = signal<string | null>(null);

  readonly tenantForm = this.fb.nonNullable.group({
    label: ['', [Validators.required, Validators.minLength(1)]],
    name: [
      '',
      [Validators.required, Validators.pattern(/^[a-zA-Z0-9]+(?:-[a-zA-Z0-9]+)*$/)],
    ],
    preferenceJson: ['{\n  "timezone": "Asia/Kolkata"\n}', [jsonObjectOrEmpty]],
  });

  readonly adminForm = this.fb.nonNullable.group(
    {
      first_name: ['', [Validators.required]],
      last_name: ['', [Validators.required]],
      email: ['', [Validators.required, Validators.email]],
      password: ['', [Validators.required, Validators.minLength(8)]],
      confirm_password: ['', [Validators.required]],
    },
    { validators: passwordsMatch },
  );

  goToAdminStep(): void {
    this.errorMessage.set(null);
    this.step.set(2);
  }

  goToTenantStep(): void {
    this.errorMessage.set(null);
    this.step.set(1);
  }

  submit(): void {
    this.tenantForm.markAllAsTouched();
    this.adminForm.markAllAsTouched();
    if (this.tenantForm.invalid || this.adminForm.invalid || this.submitting()) {
      return;
    }

    this.submitting.set(true);
    this.errorMessage.set(null);

    this.createWorkspaceService.createTenant(this.buildPayload()).subscribe({
      next: (response) => {
        this.submitting.set(false);
        void this.router.navigate(['/tenant', response.id], {
          state: { label: this.tenantForm.controls.label.value.trim() },
        });
      },
      error: (error: unknown) => {
        this.submitting.set(false);
        this.errorMessage.set(this.toErrorMessage(error));
      },
    });
  }

  private buildPayload(): TenantCreatePayload {
    const tenant = this.tenantForm.getRawValue();
    const admin = this.adminForm.getRawValue();
    const preferenceRaw = tenant.preferenceJson.trim();

    return {
      label: tenant.label.trim(),
      name: tenant.name.trim().toLowerCase(),
      preference: preferenceRaw
        ? (JSON.parse(preferenceRaw) as Record<string, unknown>)
        : null,
      admin: {
        first_name: admin.first_name.trim(),
        last_name: admin.last_name.trim(),
        email: admin.email.trim().toLowerCase(),
        password: admin.password,
      },
    };
  }

  private toErrorMessage(error: unknown): string {
    if (error instanceof HttpErrorResponse) {
      if (typeof error.error?.detail === 'string') {
        return error.error.detail;
      }
      if (error.status === 0) {
        return 'Could not reach the server. Check that the API is running.';
      }
    }
    return 'Workspace could not be created. Please try again.';
  }
}

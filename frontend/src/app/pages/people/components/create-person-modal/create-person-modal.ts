import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, output, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';

import { PeopleService } from '../../services/people.service';
import { PersonResponse } from '../../types/people.types';

@Component({
  selector: 'app-create-person-modal',
  imports: [ReactiveFormsModule],
  templateUrl: './create-person-modal.html',
})
export class CreatePersonModal {
  private readonly fb = inject(FormBuilder);
  private readonly peopleService = inject(PeopleService);

  readonly closed = output<void>();
  readonly created = output<PersonResponse>();

  readonly submitting = signal(false);
  readonly errorMessage = signal<string | null>(null);
  readonly showPassword = signal(false);

  readonly form = this.fb.nonNullable.group({
    first_name: ['', [Validators.required]],
    last_name: ['', [Validators.required]],
    email: ['', [Validators.required, Validators.email]],
    password: ['', [Validators.required, Validators.minLength(8)]],
  });

  onBackdropClick(event: MouseEvent): void {
    if (event.target === event.currentTarget && !this.submitting()) {
      this.closed.emit();
    }
  }

  onCancel(): void {
    if (this.submitting()) {
      return;
    }
    this.closed.emit();
  }

  submit(): void {
    this.form.markAllAsTouched();
    if (this.form.invalid || this.submitting()) {
      return;
    }

    this.submitting.set(true);
    this.errorMessage.set(null);

    const value = this.form.getRawValue();
    this.peopleService
      .createPerson({
        first_name: value.first_name.trim(),
        last_name: value.last_name.trim(),
        email: value.email.trim().toLowerCase(),
        password: value.password,
      })
      .subscribe({
        next: (person) => {
          this.submitting.set(false);
          this.created.emit(person);
        },
        error: (error: unknown) => {
          this.submitting.set(false);
          this.errorMessage.set(this.toErrorMessage(error));
        },
      });
  }

  private toErrorMessage(error: unknown): string {
    if (error instanceof HttpErrorResponse) {
      if (error.status === 409) {
        return 'A person with this email already exists in the workspace.';
      }
      if (error.status === 0) {
        return 'Could not reach the server. Check that the API is running.';
      }
      if (typeof error.error?.detail === 'string') {
        return error.error.detail;
      }
    }
    return 'Person could not be created. Please try again.';
  }
}

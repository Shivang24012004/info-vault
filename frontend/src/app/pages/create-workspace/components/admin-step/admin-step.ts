import { Component, input, output, signal } from '@angular/core';
import { FormGroup, ReactiveFormsModule } from '@angular/forms';

@Component({
  selector: 'app-admin-step',
  imports: [ReactiveFormsModule],
  templateUrl: './admin-step.html',
})
export class AdminStep {
  readonly form = input.required<FormGroup>();
  readonly submitting = input(false);
  readonly back = output<void>();
  readonly submitForm = output<void>();

  readonly showPassword = signal(false);
  readonly showConfirmPassword = signal(false);

  onSubmit(): void {
    this.form().markAllAsTouched();
    if (this.form().invalid || this.submitting()) {
      return;
    }
    this.submitForm.emit();
  }
}

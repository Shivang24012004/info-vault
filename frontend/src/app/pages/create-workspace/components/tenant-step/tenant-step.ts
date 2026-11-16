import { Component, input, output } from '@angular/core';
import { FormGroup, ReactiveFormsModule } from '@angular/forms';

@Component({
  selector: 'app-tenant-step',
  imports: [ReactiveFormsModule],
  templateUrl: './tenant-step.html',
})
export class TenantStep {
  readonly form = input.required<FormGroup>();
  readonly next = output<void>();

  onContinue(): void {
    this.form().markAllAsTouched();
    if (this.form().invalid) {
      return;
    }
    this.next.emit();
  }
}

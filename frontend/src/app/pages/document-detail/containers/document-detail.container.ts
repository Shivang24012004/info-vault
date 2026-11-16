import { Component, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute } from '@angular/router';
import { map } from 'rxjs';

import { TenantContextService } from '../../../core/tenant/tenant-context.service';

@Component({
  selector: 'app-document-detail-page',
  template: `
    <h1>Document detail</h1>
    <p>Tenant ID: {{ tenantId() }}</p>
    <p>Document ID: {{ documentId() }}</p>
  `,
})
export class DocumentDetailContainer {
  private readonly route = inject(ActivatedRoute);
  private readonly tenantContext = inject(TenantContextService);

  readonly tenantId = this.tenantContext.tenantId;
  readonly documentId = toSignal(
    this.route.paramMap.pipe(map((params) => params.get('documentId'))),
    { initialValue: this.route.snapshot.paramMap.get('documentId') },
  );
}

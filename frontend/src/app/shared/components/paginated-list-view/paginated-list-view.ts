import { NgTemplateOutlet } from '@angular/common';
import {
  ChangeDetectionStrategy,
  Component,
  EventEmitter,
  Input,
  Output,
  TemplateRef,
  inject,
} from '@angular/core';
import { Router } from '@angular/router';

export type PaginatedListRoute = string | readonly (string | number)[];

@Component({
  selector: 'app-paginated-list-view',
  templateUrl: './paginated-list-view.html',
  styleUrl: './paginated-list-view.css',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [NgTemplateOutlet],
})
export class PaginatedListView<T> {
  private readonly router = inject(Router);

  @Input() items: T[] = [];
  @Input({ required: true })
  itemTemplate!: TemplateRef<{ $implicit: T }>;

  @Input() page = 1;
  @Input() pageSize = 20;

  @Input() loading = false;
  @Input() error: string | null = null;

  @Input() emptyMessage = 'No records found.';
  @Input() loadingMessage = 'Loading records...';

  @Input() showPagination = true;

  @Input() isClickable = false;
  @Input() route?: (item: T) => PaginatedListRoute;
  @Input() openNewTab = false;

  @Output() pageChange = new EventEmitter<number>();
  @Output() itemClick = new EventEmitter<T>();

  get canGoPrevious(): boolean {
    return this.page > 1 && !this.loading;
  }

  get canGoNext(): boolean {
    return this.items.length >= this.pageSize && !this.loading;
  }

  previousPage(): void {
    if (!this.canGoPrevious) {
      return;
    }
    this.pageChange.emit(this.page - 1);
  }

  nextPage(): void {
    if (!this.canGoNext) {
      return;
    }
    this.pageChange.emit(this.page + 1);
  }

  onItemClick(item: T): void {
    if (!this.isClickable) {
      return;
    }

    this.itemClick.emit(item);

    if (!this.route) {
      return;
    }

    const target = this.route(item);
    const commands = typeof target === 'string' ? [target] : [...target];

    if(this.openNewTab) {
      const url = this.router.createUrlTree(commands);
      window.open(this.router.serializeUrl(url), '_blank', 'noopener,noreferrer');
    } else {
      void this.router.navigate(commands);
    }
  }
}

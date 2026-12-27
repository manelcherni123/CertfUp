import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatTooltipModule } from '@angular/material/tooltip';
import { RouterLink } from '@angular/router';

import { Notification } from '../core/models/models';
import { NotificationsService } from '../core/services/api.services';
import { AuthService } from '../core/services/auth.service';
import { DialogService } from '../core/services/dialog.service';
import { ToastService } from '../core/services/toast.service';
import { apiError } from '../core/utils/format';
import { EmptyStateComponent } from '../shared/components/empty-state.component';
import { FrDatePipe } from '../shared/pipes/format.pipes';
import {
  NOTIFICATION_ICONS,
  NOTIFICATION_TONES,
  NotificationDetailComponent,
} from './notification-detail.component';

@Component({
  selector: 'app-notifications',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterLink, MatButtonModule, MatTooltipModule, EmptyStateComponent, FrDatePipe],
  templateUrl: './notifications.component.html',
  styleUrl: './notifications.component.scss',
})
export class NotificationsComponent {
  private service = inject(NotificationsService);
  private dialog = inject(DialogService);
  private toast = inject(ToastService);
  readonly auth = inject(AuthService);
  readonly user = this.auth.currentUser;
  readonly isAdmin = this.auth.isAdmin();

  readonly items = signal<Notification[]>([]);
  readonly loading = signal(true);
  readonly error = signal('');
  readonly filter = signal<'all' | 'unread' | 'read'>('all');
  readonly typeFilter = signal<string>('all');
  readonly busyId = signal<number | null>(null);
  readonly busyAll = signal(false);
  readonly icons = NOTIFICATION_ICONS;
  readonly tones = NOTIFICATION_TONES;

  readonly unreadCount = computed(() => this.items().filter((n) => !n.lue).length);
  readonly visible = computed(() => {
    const f = this.filter();
    const t = this.typeFilter();
    return this.items().filter((n) =>
      (f === 'all' || (f === 'unread' ? !n.lue : n.lue)) &&
      (t === 'all' || n.type === t));
  });

  constructor() { this.load(); }

  load(): void {
    this.loading.set(true);
    this.error.set('');
    this.service.list().subscribe({
      next: (r) => {
        this.items.set(r.results);
        this.syncCount();
        this.loading.set(false);
      },
      error: (e) => { this.error.set(apiError(e)); this.loading.set(false); },
    });
  }

  private syncCount(): void {
    this.service.setUnreadCount(this.unreadCount());
  }

  private replace(n: Notification): void {
    this.items.update((list) => list.map((item) => item.id === n.id ? n : item));
    this.syncCount();
  }

  open(n: Notification): void {
    if (!n.lue) this.markRead(n, false);
    this.dialog.open(NotificationDetailComponent, n, { width: '520px' });
  }

  markRead(n: Notification, notify = true): void {
    if (n.lue) return;
    this.busyId.set(n.id);
    this.service.markRead(n.id).subscribe({
      next: (updated) => {
        this.replace({ ...n, ...updated });
        this.busyId.set(null);
        if (notify) this.toast.success('Notification marquée comme lue.');
      },
      error: (e) => {
        this.busyId.set(null);
        this.toast.error(apiError(e, 'Impossible de mettre à jour cette notification.'));
      },
    });
  }

  markAllRead(): void {
    if (this.unreadCount() === 0) return;
    this.busyAll.set(true);
    this.service.markAllRead().subscribe({
      next: () => {
        this.items.update((list) => list.map((n) => n.lue ? n : { ...n, lue: true }));
        this.syncCount();
        this.busyAll.set(false);
        this.toast.success('Toutes les notifications ont été marquées comme lues.');
      },
      error: (e) => {
        this.busyAll.set(false);
        this.toast.error(apiError(e, 'Impossible de marquer les notifications comme lues.'));
      },
    });
  }

  deleteOne(n: Notification): void {
    this.dialog.confirm({
      title: 'Supprimer cette notification ?',
      message: 'Cette notification sera définitivement effacée de votre liste.',
      icon: 'delete', tone: 'danger', confirmLabel: 'Supprimer',
    }).subscribe((ok) => {
      if (!ok) return;
      this.busyId.set(n.id);
      this.service.delete(n.id).subscribe({
        next: () => {
          this.items.update((list) => list.filter((item) => item.id !== n.id));
          this.syncCount();
          this.busyId.set(null);
          this.toast.success('Notification supprimée.');
        },
        error: (e) => {
          this.busyId.set(null);
          this.toast.error(apiError(e, 'Impossible de supprimer cette notification.'));
        },
      });
    });
  }

  deleteAll(): void {
    if (!this.items().length) return;
    this.dialog.confirm({
      title: 'Supprimer toutes les notifications ?',
      message: 'Toutes vos notifications seront définitivement effacées. Cette action est irréversible.',
      icon: 'delete_sweep', tone: 'danger', confirmLabel: 'Tout supprimer',
    }).subscribe((ok) => {
      if (!ok) return;
      this.busyAll.set(true);
      this.service.deleteAll().subscribe({
        next: () => {
          this.items.set([]);
          this.syncCount();
          this.busyAll.set(false);
          this.toast.success('Toutes les notifications ont été supprimées.');
        },
        error: (e) => {
          this.busyAll.set(false);
          this.toast.error(apiError(e, 'Impossible de supprimer les notifications.'));
        },
      });
    });
  }
}

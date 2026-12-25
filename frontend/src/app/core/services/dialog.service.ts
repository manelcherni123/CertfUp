import { ComponentType } from '@angular/cdk/portal';
import { Injectable, inject } from '@angular/core';
import { MatDialog, MatDialogConfig, MatDialogRef } from '@angular/material/dialog';
import { Observable } from 'rxjs';

import { ConfirmData, ConfirmDialogComponent } from '../../shared/components/confirm-dialog.component';

/** Opens Certi-Up styled dialogs (never alert/confirm/prompt). */
@Injectable({ providedIn: 'root' })
export class DialogService {
  private dialog = inject(MatDialog);

  open<T, D = unknown, R = unknown>(component: ComponentType<T>, data?: D, config: MatDialogConfig<D> = {}): MatDialogRef<T, R> {
    return this.dialog.open<T, D, R>(component, {
      data,
      panelClass: 'cu-dialog',
      backdropClass: ['cdk-overlay-dark-backdrop', 'cu-backdrop'],
      autoFocus: 'first-tabbable',
      restoreFocus: true,
      maxWidth: '96vw',
      width: config.width ?? '560px',
      ...config,
    });
  }

  confirm<R = boolean>(data: ConfirmData): Observable<R | false | undefined> {
    return this.open<ConfirmDialogComponent, ConfirmData, R | false>(ConfirmDialogComponent, data, { width: '480px' }).afterClosed();
  }
}

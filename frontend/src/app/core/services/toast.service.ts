import { Injectable, inject } from '@angular/core';
import { MatSnackBar } from '@angular/material/snack-bar';

import { ToastComponent, ToastKind } from '../../shared/components/toast.component';

@Injectable({ providedIn: 'root' })
export class ToastService {
  private snack = inject(MatSnackBar);

  private open(kind: ToastKind, message: string, duration = 4200) {
    this.snack.openFromComponent(ToastComponent, {
      data: { kind, message },
      duration,
      horizontalPosition: 'right',
      verticalPosition: 'bottom',
      panelClass: ['cu-toast', kind],
      politeness: kind === 'error' ? 'assertive' : 'polite',
    });
  }
  success(message: string) { this.open('success', message); }
  error(message: string) { this.open('error', message, 6000); }
  warning(message: string) { this.open('warning', message, 5500); }
  info(message: string) { this.open('info', message); }
}

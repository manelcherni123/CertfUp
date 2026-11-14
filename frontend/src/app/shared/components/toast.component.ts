import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { MAT_SNACK_BAR_DATA, MatSnackBarRef } from '@angular/material/snack-bar';

export type ToastKind = 'success' | 'error' | 'warning' | 'info';
const ICONS: Record<ToastKind, string> = { success: 'check_circle', error: 'error', warning: 'warning', info: 'info' };

@Component({
  selector: 'app-toast',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="t">
      <span class="material-symbols-rounded icon-fill t__icon" [class]="data.kind">{{ icons[data.kind] }}</span>
      <span class="t__msg">{{ data.message }}</span>
      <button type="button" class="t__close" (click)="ref.dismiss()" aria-label="Fermer la notification">
        <span class="material-symbols-rounded">close</span>
      </button>
    </div>
  `,
  styles: `
    .t { display: flex; align-items: center; gap: 10px; min-width: 240px; max-width: 420px; }
    .t__icon { font-size: 22px; }
    .t__icon.success { color: var(--c-success); } .t__icon.error { color: var(--c-error); }
    .t__icon.warning { color: var(--c-warning); } .t__icon.info { color: var(--c-royal); }
    .t__msg { flex: 1; font-size: var(--fs-sm); color: var(--text); line-height: 1.4; }
    .t__close { border: 0; background: none; color: var(--text-subtle); cursor: pointer; border-radius: var(--r-xs); display: grid; place-items: center; padding: 2px; }
    .t__close:hover { color: var(--text); background: var(--surface-3); }
  `,
})
export class ToastComponent {
  readonly data = inject<{ kind: ToastKind; message: string }>(MAT_SNACK_BAR_DATA);
  readonly ref = inject(MatSnackBarRef);
  readonly icons = ICONS;
}

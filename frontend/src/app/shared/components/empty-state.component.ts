import { ChangeDetectionStrategy, Component, input } from '@angular/core';

import { IllustrationComponent, IllustrationName } from './illustration.component';

@Component({
  selector: 'app-empty-state',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [IllustrationComponent],
  template: `
    <app-illustration [name]="illustration()" class="es__ill" />
    <div class="es__text">
      <h3>{{ title() }}</h3>
      @if (text()) { <p>{{ text() }}</p> }
      <div class="es__actions"><ng-content /></div>
    </div>
  `,
  styles: `
    :host { display: grid; grid-template-columns: minmax(140px, 220px) 1fr; gap: var(--sp-5); align-items: center;
      background: var(--surface); border: 1px dashed var(--border-strong); border-radius: var(--r-lg);
      padding: var(--sp-6); animation: appear 380ms var(--ease) both; }
    .es__text { display: grid; gap: var(--sp-2); max-width: 52ch; }
    p { color: var(--text-muted); }
    .es__actions { display: flex; gap: var(--sp-2); flex-wrap: wrap; margin-top: var(--sp-2); }
    .es__actions:empty { display: none; }
    @media (max-width: 640px) { :host { grid-template-columns: 1fr; text-align: center; padding: var(--sp-5); }
      .es__ill { max-width: 180px; margin: 0 auto; } .es__actions { justify-content: center; } }
  `,
})
export class EmptyStateComponent {
  readonly illustration = input<IllustrationName>('empty');
  readonly title = input.required<string>();
  readonly text = input<string>('');
}

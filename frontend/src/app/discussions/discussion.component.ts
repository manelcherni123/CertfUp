import { ChangeDetectionStrategy, Component, ElementRef, Injector, afterNextRender, inject, input, signal, viewChild } from '@angular/core';
import { DatePipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';

import { MessageDiscussion } from '../core/models/models';
import { DiscussionService } from '../core/services/api.services';
import { AuthService } from '../core/services/auth.service';
import { apiError } from '../core/utils/format';

/** Fil de discussion d'une certification (F25), commun aux étudiants et aux administrateurs. */
@Component({
  selector: 'app-discussion',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [FormsModule, MatButtonModule, MatFormFieldModule, MatInputModule, DatePipe],
  templateUrl: './discussion.component.html',
  styleUrl: './discussion.component.scss',
})
export class DiscussionComponent {
  private api = inject(DiscussionService);
  private auth = inject(AuthService);
  private injector = inject(Injector);

  readonly certificationId = input.required<number>();
  readonly certificationName = input.required<string>();
  readonly maxLength = 2000;

  readonly messages = signal<MessageDiscussion[]>([]);
  readonly hasOlder = signal(false);
  readonly loading = signal(true);
  readonly refreshing = signal(false);
  readonly loadingOlder = signal(false);
  readonly sending = signal(false);
  readonly loadError = signal('');
  readonly sendError = signal('');
  readonly replyTo = signal<MessageDiscussion | null>(null);
  draft = '';

  private readonly list = viewChild<ElementRef<HTMLElement>>('list');
  private readonly input = viewChild<ElementRef<HTMLTextAreaElement>>('input');

  ngOnInit(): void {
    this.draft = this.api.drafts.get(this.draftKey()) ?? '';
    this.refresh();
  }

  /** Recharge les messages récents en conservant les anciens déjà affichés. */
  refresh(): void {
    this.refreshing.set(true);
    this.loadError.set('');
    this.api.messages(this.certificationId()).subscribe({
      next: ({ results, a_plus }) => {
        const current = this.messages();
        const overlaps = results.length > 0 && current.some((m) => m.id >= results[0].id);
        if (overlaps || (!a_plus && results.length)) {
          const older = current.filter((m) => m.id < results[0].id);
          this.messages.set([...older, ...results]);
          if (!older.length) this.hasOlder.set(a_plus);
        } else {
          this.messages.set(results);
          this.hasOlder.set(a_plus);
        }
        this.loading.set(false);
        this.refreshing.set(false);
        this.scrollToEnd();
      },
      error: (e) => {
        this.loadError.set(apiError(e));
        this.loading.set(false);
        this.refreshing.set(false);
      },
    });
  }

  loadOlder(): void {
    const first = this.messages()[0];
    if (!first) return;
    this.loadingOlder.set(true);
    this.loadError.set('');
    this.api.messages(this.certificationId(), first.id).subscribe({
      next: ({ results, a_plus }) => {
        this.messages.update((list) => [...results, ...list]);
        this.hasOlder.set(a_plus);
        this.loadingOlder.set(false);
      },
      error: (e) => { this.loadError.set(apiError(e)); this.loadingOlder.set(false); },
    });
  }

  reply(message: MessageDiscussion): void {
    this.replyTo.set(message);
    this.sendError.set('');
    this.input()?.nativeElement.focus();
  }

  onDraftChange(value: string): void {
    this.draft = value;
    this.api.drafts.set(this.draftKey(), value);
    this.sendError.set('');
  }

  send(event?: Event): void {
    event?.preventDefault();
    const contenu = this.draft.trim();
    if (!contenu || this.sending()) return;
    this.sending.set(true);
    this.sendError.set('');
    this.api.publish(this.certificationId(), contenu, this.replyTo()?.id ?? null).subscribe({
      next: () => {
        this.onDraftChange('');
        this.replyTo.set(null);
        this.sending.set(false);
        this.refresh();
      },
      // Le texte reste dans la zone de saisie pour pouvoir réessayer.
      error: (e) => { this.sendError.set(apiError(e)); this.sending.set(false); },
    });
  }

  private draftKey(): string {
    return `${this.auth.currentUser()?.id}:${this.certificationId()}`;
  }

  private scrollToEnd(): void {
    afterNextRender(() => {
      const el = this.list()?.nativeElement;
      if (el) el.scrollTop = el.scrollHeight;
    }, { injector: this.injector });
  }
}
import { Component, OnInit, computed, signal } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { finalize } from 'rxjs';

import { RevisionService } from '../../services/revision.service';
import { RevisionTask, firstErrorMessage } from '../../interfaces';

interface TaskGroup {
  date: string;
  tasks: RevisionTask[];
}

@Component({
  selector: 'app-revision-tasks',
  styleUrl: './revision-tasks.component.scss',
  templateUrl: './revision-tasks.component.html',
})
export class RevisionTasksComponent implements OnInit {
  readonly tasks = signal<RevisionTask[]>([]);
  readonly loading = signal(true);
  readonly error = signal('');
  readonly message = signal('');
  readonly savingIds = signal<number[]>([]);

  readonly total = computed(() => this.tasks().length);
  readonly done = computed(() => this.tasks().filter((t) => t.est_terminee).length);
  readonly progress = computed(() => {
    const total = this.total();
    return total === 0 ? 0 : Math.round((this.done() / total) * 100);
  });

  readonly groups = computed<TaskGroup[]>(() => {
    const byDate = new Map<string, RevisionTask[]>();
    for (const task of this.tasks()) {
      const list = byDate.get(task.date_prevue) ?? [];
      list.push(task);
      byDate.set(task.date_prevue, list);
    }
    return [...byDate.entries()]
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([date, tasks]) => ({ date, tasks }));
  });

  constructor(private readonly revision: RevisionService) {}

  ngOnInit(): void {
    this.load();
  }

  load(): void {
    this.loading.set(true);
    this.error.set('');
    this.revision
      .list()
      .pipe(finalize(() => this.loading.set(false)))
      .subscribe({
        next: (tasks) => this.tasks.set(tasks),
        error: (err: HttpErrorResponse) =>
          this.error.set(firstErrorMessage(err, 'Impossible de charger vos tâches de révision.')),
      });
  }

  isSaving(id: number): boolean {
    return this.savingIds().includes(id);
  }

  toggle(task: RevisionTask): void {
    if (this.isSaving(task.id)) return;
    const next = !task.est_terminee;
    this.savingIds.update((ids) => [...ids, task.id]);
    this.message.set('');
    this.revision
      .setCompleted(task.id, next)
      .pipe(finalize(() => this.savingIds.update((ids) => ids.filter((i) => i !== task.id))))
      .subscribe({
        next: (updated) => {
          this.tasks.update((list) =>
            list.map((t) => (t.id === updated.id ? updated : t))
          );
        },
        error: (err: HttpErrorResponse) =>
          this.message.set(firstErrorMessage(err, 'Impossible de mettre à jour cette tâche.')),
      });
  }

  formatDate(value: string): string {
    const date = new Date(`${value}T00:00:00`);
    return date.toLocaleDateString('fr-FR', {
      weekday: 'long',
      day: 'numeric',
      month: 'long',
      year: 'numeric',
    });
  }
}

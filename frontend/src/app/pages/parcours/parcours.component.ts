import { Component, OnInit, computed, signal } from '@angular/core';
import { NgClass } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';
import { finalize } from 'rxjs';

import { JourneyService } from '../../services/journey.service';
import { STATUTS_PARCOURS } from '../../constants';
import {
  JourneyItem,
  StatutParcours,
  firstErrorMessage,
  formatHeures,
  formatPrice,
} from '../../interfaces';

@Component({
  selector: 'app-parcours',
  imports: [NgClass, FormsModule, RouterLink],
  styleUrl: './parcours.component.scss',
  templateUrl: './parcours.component.html',
})
export class ParcoursComponent implements OnInit {
  readonly statuts = STATUTS_PARCOURS;
  readonly formatPrice = formatPrice;
  readonly formatHeures = formatHeures;

  items = signal<JourneyItem[]>([]);
  loading = signal(true);
  error = signal('');
  message = signal('');
  statutFilter = signal<'' | StatutParcours>('');

  filtered = computed(() => {
    const filter = this.statutFilter();
    const list = this.items();
    return filter ? list.filter((i) => i.statut === filter) : list;
  });

  totalHeures = computed(() =>
    this.items().reduce((sum, i) => sum + i.certification.duree_preparation_heures, 0)
  );

  constructor(private readonly journey: JourneyService) {}

  ngOnInit(): void {
    this.loadItems();
  }

  loadItems(): void {
    this.loading.set(true);
    this.error.set('');
    this.journey
      .list()
      .pipe(finalize(() => this.loading.set(false)))
      .subscribe({
        next: (data) => this.items.set(data),
        error: (err: HttpErrorResponse) =>
          this.error.set(firstErrorMessage(err, 'Impossible de charger votre parcours.')),
      });
  }

  statutBadge(statut: StatutParcours): string {
    if (statut === 'obtenue') return 'badge-success';
    if (statut === 'abandonnee') return 'badge-danger';
    return 'badge-warning';
  }

  countBy(statut: StatutParcours): number {
    return this.items().filter((i) => i.statut === statut).length;
  }

  remove(item: JourneyItem): void {
    if (!confirm(`Retirer « ${item.certification.nom} » de votre parcours ?`)) return;
    this.message.set('');
    this.journey.remove(item.id).subscribe({
      next: () => {
        this.items.update((list) => list.filter((i) => i.id !== item.id));
        this.message.set('La certification a été retirée de votre parcours.');
      },
      error: (err: HttpErrorResponse) =>
        this.message.set(firstErrorMessage(err, 'Impossible de retirer cet élément.')),
    });
  }
}
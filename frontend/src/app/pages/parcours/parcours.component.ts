import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';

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
  imports: [CommonModule, FormsModule, RouterLink],
  styleUrl: './parcours.component.scss',
  templateUrl: './parcours.component.html',
})
export class ParcoursComponent implements OnInit {
  readonly statuts = STATUTS_PARCOURS;
  readonly formatPrice = formatPrice;
  readonly formatHeures = formatHeures;

  items: JourneyItem[] = [];
  loading = true;
  error = '';
  message = '';
  statutFilter: '' | StatutParcours = '';

  constructor(private readonly journey: JourneyService) {}

  ngOnInit(): void {
    this.loadItems();
  }

  loadItems(): void {
    this.loading = true;
    this.error = '';
    this.journey.list().subscribe({
      next: (data) => {
        this.items = data;
        this.loading = false;
      },
      error: (err: HttpErrorResponse) => {
        this.loading = false;
        this.error = firstErrorMessage(err, "Impossible de charger votre parcours.");
      },
    });
  }

  filtered(): JourneyItem[] {
    if (!this.statutFilter) return this.items;
    return this.items.filter((i) => i.statut === this.statutFilter);
  }

  statutBadge(statut: StatutParcours): string {
    if (statut === 'obtenue') return 'badge-success';
    if (statut === 'abandonnee') return 'badge-danger';
    return 'badge-warning';
  }

  onStatutChange(item: JourneyItem, value: string): void {
    const statut = value as StatutParcours;
    this.message = '';
    this.journey.updateStatut(item.id, statut).subscribe({
      next: (updated) => {
        item.statut = updated.statut;
        item.statut_label = updated.statut_label;
        this.message = `Statut mis à jour : ${updated.statut_label}.`;
      },
      error: (err: HttpErrorResponse) => {
        this.message = firstErrorMessage(err, "Impossible de mettre à jour le statut.");
      },
    });
  }

  remove(item: JourneyItem): void {
    if (!confirm(`Retirer « ${item.certification.nom} » de votre parcours ?`)) return;
    this.message = '';
    this.journey.remove(item.id).subscribe({
      next: () => {
        this.items = this.items.filter((i) => i.id !== item.id);
        this.message = 'La certification a été retirée de votre parcours.';
      },
      error: (err: HttpErrorResponse) => {
        this.message = firstErrorMessage(err, "Impossible de retirer cet élément.");
      },
    });
  }

  countBy(statut: StatutParcours): number {
    return this.items.filter((i) => i.statut === statut).length;
  }

  totalHeures(): number {
    return this.items.reduce((sum, i) => sum + i.certification.duree_preparation_heures, 0);
  }
}
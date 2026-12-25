import { ChangeDetectionStrategy, Component, input } from '@angular/core';

export type ChessPiece = 'pawn' | 'rook' | 'king';

/** Motif purement décoratif : une pièce d'échecs stylisée (dessin original), colorée via `currentColor`. */
@Component({
  selector: 'app-chess-motif',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { 'aria-hidden': 'true' },
  template: `
    <svg viewBox="0 0 64 64" fill="currentColor">
      @switch (piece()) {
        @case ('rook') {
          <path d="M21 13h6v5h4v-5h2v5h4v-5h6v14H21z" />
          <path d="M24 27h16l2 18H22z" />
          <rect x="19" y="45" width="26" height="6" rx="2" />
        }
        @case ('king') {
          <path d="M30 6h4v5h5v4h-5v5h-4v-5h-5v-4h5z" />
          <path d="M24 25q8-5 16 0l-3 6H27z" />
          <path d="M27 31h10l3 14H24z" />
          <rect x="20" y="45" width="24" height="6" rx="2" />
        }
        @default {
          <circle cx="32" cy="19" r="7" />
          <rect x="24" y="27" width="16" height="4" rx="2" />
          <path d="M27 31q1 9-4 15h18q-5-6-4-15z" />
          <rect x="20" y="46" width="24" height="6" rx="2.5" />
        }
      }
    </svg>
  `,
  styles: `
    :host { display: inline-block; width: var(--motif-size, 48px); height: var(--motif-size, 48px); line-height: 0; }
    svg { width: 100%; height: 100%; }
  `,
})
export class ChessMotifComponent {
  readonly piece = input<ChessPiece>('pawn');
}

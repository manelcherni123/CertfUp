import { Pipe, PipeTransform } from '@angular/core';

import { NR, formatAmount, formatDate, formatMinutes, formatPct, triState } from '../../core/utils/format';

@Pipe({ name: 'minutes' })
export class MinutesPipe implements PipeTransform {
  transform(value: number | null | undefined): string { return formatMinutes(value); }
}

@Pipe({ name: 'nr' })
export class NrPipe implements PipeTransform {
  transform(value: unknown, suffix = ''): string {
    if (value === null || value === undefined || value === '' || (Array.isArray(value) && !value.length)) return NR;
    return `${value}${suffix}`;
  }
}

@Pipe({ name: 'frDate' })
export class FrDatePipe implements PipeTransform {
  transform(value: string | null | undefined, style: 'long' | 'short' | 'day' | 'time' = 'long'): string {
    const opts: Record<string, Intl.DateTimeFormatOptions> = {
      long: { day: 'numeric', month: 'long', year: 'numeric' },
      short: { day: '2-digit', month: '2-digit', year: 'numeric' },
      day: { weekday: 'long', day: 'numeric', month: 'long' },
      time: { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' },
    };
    if (style === 'time' && value) return new Date(value).toLocaleString('fr-FR', opts['time']);
    return formatDate(value, opts[style]);
  }
}

@Pipe({ name: 'amount' })
export class AmountPipe implements PipeTransform {
  transform(value: string | null, devise: string | null): string { return formatAmount(value, devise); }
}

@Pipe({ name: 'yesNo' })
export class YesNoPipe implements PipeTransform {
  transform(value: boolean | null | undefined): string { return triState(value); }
}

@Pipe({ name: 'pct' })
export class PctPipe implements PipeTransform {
  transform(value: string | number | null | undefined): string { return formatPct(value); }
}

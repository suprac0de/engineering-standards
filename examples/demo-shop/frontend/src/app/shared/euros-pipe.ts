import { Pipe, PipeTransform } from '@angular/core';

import { formatCents } from './format-price';

@Pipe({ name: 'euros' })
export class EurosPipe implements PipeTransform {
  transform(cents: number): string {
    return formatCents(cents);
  }
}

import { Injectable, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute } from '@angular/router';

/**
 * With the fake feed, `?scenario=disrupted` and `?at=17:10` in the address choose the made-up day and time.
 * They are passed straight to the API and kept when moving between screens.
 */
@Injectable({ providedIn: 'root' })
export class Demo {
  private readonly query = toSignal(inject(ActivatedRoute).queryParamMap);

  params(): { scenario?: string; at?: string } {
    const query = this.query();
    const scenario = query?.get('scenario') ?? undefined;
    const at = query?.get('at') ?? undefined;
    return { ...(scenario ? { scenario } : {}), ...(at ? { at } : {}) };
  }
}

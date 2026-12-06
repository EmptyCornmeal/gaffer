import { describe, it, expect } from 'vitest'
import { readFileSync, existsSync } from 'node:fs'
import { join } from 'node:path'
import { parseDecision, parseLive, parseReview, parseNotifications } from './weekly'
import { parseStrategy } from './strategy'
import { parseBacktest } from './backtest'

// The artifacts this build actually serves, parsed by the parsers that will do
// it in the browser.
//
// Unit tests use hand-written fixtures, which is exactly why they cannot catch
// the failure that matters: the pipeline writing a shape the front-end refuses.
// This closes the loop against the real published files, so a version bump on
// one side without the other fails here rather than on a phone.

const D = join(process.cwd(), 'public', 'data')
const present = existsSync(join(D, 'meta.json'))
const has = (n: string): boolean => existsSync(join(D, n))
const read = (n: string): unknown =>
  existsSync(join(D, n)) ? JSON.parse(readFileSync(join(D, n), 'utf8')) : null

describe.runIf(present)('the published artifacts parse in this build', () => {
  it('decision.json', () => {
    // A manager artifact: absent from the public (generic) build by design.
    const s = parseDecision(read('decision.json'))
    expect(s.kind, JSON.stringify(s).slice(0, 300)).toBe(has('decision.json') ? 'ok' : 'missing')
  })

  it('live.json', () => {
    // A manager artifact: absent from the public (generic) build by design.
    const s = parseLive(read('live.json'))
    expect(s.kind, JSON.stringify(s).slice(0, 300)).toBe(has('live.json') ? 'ok' : 'missing')
  })

  it('strategy.json', () => {
    // A manager artifact: absent from the public (generic) build by design.
    const s = parseStrategy(read('strategy.json'))
    expect(s.kind, JSON.stringify(s).slice(0, 300)).toBe(has('strategy.json') ? 'ok' : 'missing')
  })

  it('notifications.json', () => {
    const s = parseNotifications(read('notifications.json'))
    expect(s.kind, JSON.stringify(s).slice(0, 300)).toBe('ok')
  })

  it('backtest.json', () => {
    const s = parseBacktest(read('backtest.json'))
    expect(s.kind, JSON.stringify(s).slice(0, 300)).toBe('ok')
  })

  it('published notifications are dry-run', () => {
    const s = parseNotifications(read('notifications.json'))
    if (s.kind === 'ok') expect(s.data.result.dry_run).toBe(true)
  })

  it('a generic build carries no manager data', () => {
    // Privacy: the public site is a generic build. `python -m gaffer.privacy`
    // is the publish gate; this holds the served tree to the same rule. A
    // personalised build on a private machine is out of scope here.
    const meta = read('meta.json') as Record<string, unknown>
    if (meta.build_mode !== 'generic') return
    for (const n of ['my_team', 'plan', 'strategy', 'decision', 'live', 'review', 'verdict'])
      expect(has(`${n}.json`), `${n}.json is published`).toBe(false)
    expect(meta.entry_id ?? null).toBe(null)
    expect(meta.league_ids ?? []).toEqual([])
  })

  it('a missing optional artifact is `missing`, never malformed', () => {
    // review.json legitimately does not exist until a gameweek has finished.
    const s = parseReview(read('review.json'))
    expect(['ok', 'missing']).toContain(s.kind)
  })
})

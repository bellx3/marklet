import { describe, it, expect, beforeAll } from 'vitest';
import { appendFileSync, rmSync } from 'node:fs';
import { join } from 'node:path';
import { createMarkdownIt } from './renderer';
import { renderProgressive } from './render-pipeline';
import { getSamples, clearSamples } from '../utils/perf';

/**
 * I-01 성능 베이스라인.
 *
 * ★ 실제 렌더 경로를 재는 것이 목적이다(목이 아니다). 수치는 보고서에 옮기고,
 *   I-02가 같은 시험으로 전후 비교한다. 임계값은 느슨하게 잡았다 — 베이스라인은
 *   '깨졌나'를 보는 것이지 최적화를 단정하지 않는다.
 *
 * ★ jsdom에는 스타일·레이아웃·페인트가 없어 doc:stall-max 는 하한이다.
 *   부팅·실창 스크롤은 Q-02에서 잰다.
 */

const BLOCK = [
    '## 제목',
    '',
    '문단입니다. **굵게** 그리고 `코드`와 [링크](https://example.com).',
    '',
    '- 목록',
    '  - 중첩',
    '',
    '> 인용',
    '',
    '| a | b |',
    '| --- | --- |',
    '| 1 | 2 |',
    '',
    '```js',
    'const x = 1;',
    '```',
    '',
].join('\n');

function docForBytes(target: number): string {
    const reps = Math.max(1, Math.ceil(target / BLOCK.length));
    return BLOCK.repeat(reps);
}

function median(xs: number[]): number {
    const sorted = [...xs].sort((a, b) => a - b);
    return sorted[Math.floor(sorted.length / 2)];
}

const TARGETS = [
    { label: '5KB', bytes: 5 * 1024 },
    { label: '50KB', bytes: 50 * 1024 },
    { label: '250KB', bytes: 250 * 1024 },
];
const RESULTS_PATH = join(process.cwd(), '_작업관리', 'scratch', 'I-01', 'results.jsonl');

describe('성능 베이스라인 (I-01)', () => {
    beforeAll(() => {
        rmSync(RESULTS_PATH, { force: true });
    });
    for (const { label, bytes } of TARGETS) {
        const reps = bytes >= 200 * 1024 ? 3 : 5;
        it(`${label} 문서의 parse·render·progressive 중앙값`, async () => {
            const source = docForBytes(bytes);
            const parses: number[] = [];
            const renders: number[] = [];
            const progressives: number[] = [];
            const chunkMaxes: number[] = [];
            const stallMaxes: number[] = [];

            for (let r = 0; r < reps; r++) {
                const md = createMarkdownIt({ breaks: true });

                let t0 = performance.now();
                md.parse(source, {});
                parses.push(performance.now() - t0);

                t0 = performance.now();
                md.render(source);
                renders.push(performance.now() - t0);

                clearSamples();
                const container = document.createElement('div');
                t0 = performance.now();
                const handle = renderProgressive(md, source, container);
                await handle.complete;
                progressives.push(performance.now() - t0);
                for (const s of getSamples()) {
                    if (s.name === 'doc:chunk-max') chunkMaxes.push(s.ms);
                    if (s.name === 'doc:chunk-stall-max') stallMaxes.push(s.ms);
                }
            }

            const p = median(parses);
            const rn = median(renders);
            const pr = median(progressives);
            // 통과한 시험의 console 출력은 vitest가 숨기므로 파일로 남긴다.
            appendFileSync(
                RESULTS_PATH,
                JSON.stringify({
                    label,
                    chars: source.length,
                    reps,
                    parseMedianMs: Number(p.toFixed(1)),
                    renderMedianMs: Number(rn.toFixed(1)),
                    progressiveMedianMs: Number(pr.toFixed(1)),
                    chunkMaxMedianMs: Number(median(chunkMaxes).toFixed(1)),
                    chunkStallMaxMedianMs: Number(median(stallMaxes).toFixed(1)),
                }) + '\n',
            );
            console.info(
                `BASELINE ${label} (실제 ${source.length}자): parse ${p.toFixed(1)}ms, render ${rn.toFixed(1)}ms, progressive ${pr.toFixed(1)}ms, chunk-max ${median(chunkMaxes).toFixed(1)}ms, stall-max ${median(stallMaxes).toFixed(1)}ms`,
            );
            expect(p).toBeLessThan(2000);
            expect(rn).toBeLessThan(2000);
            // jsdom 양보는 setTimeout 기반이라 청크마다 타이머 비용이 더해진다.
            // 베이스라인은 '깨졌나'만 보므로 임계값은 넓게 잡는다.
            expect(pr).toBeLessThan(60000);
        }, 120000);
    }
});

import { describe, it, expect, beforeAll } from 'vitest';
import { appendFileSync, mkdirSync, rmSync } from 'node:fs';
import { join } from 'node:path';
import { createMarkdownIt } from './renderer';
import { sliceTokens } from './render-pipeline';
import { sanitize } from './sanitize';
import { liftTaskCheckedState, postProcessSection } from './post-process';

/**
 * I-02 청크당 고정 비용 분리 측정.
 *
 * renderRange() 의 단계를 따로 재서 어떤 단계가 chunk-max 를 지배하는지 본다.
 * 결과는 _작업관리/scratch/I-02/breakdown.jsonl 에 남긴다.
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
    '![고양이](https://example.com/cat.png)',
    '',
].join('\n');

const RESULTS_PATH = join(process.cwd(), '_작업관리', 'scratch', 'I-02', 'breakdown.jsonl');

function median(xs: number[]): number {
    const sorted = [...xs].sort((a, b) => a - b);
    return sorted[Math.floor(sorted.length / 2)];
}

describe('청크당 고정 비용 분리 (I-02)', () => {
    beforeAll(() => {
        mkdirSync(join(process.cwd(), '_작업관리', 'scratch', 'I-02'), { recursive: true });
        rmSync(RESULTS_PATH, { force: true });
    });

    it('50KB 문서 청크의 단계별 중앙값', () => {
        const source = BLOCK.repeat(Math.ceil((50 * 1024) / BLOCK.length));
        const md = createMarkdownIt({ breaks: true });
        const env: Record<string, unknown> = {};
        const tokens = md.parse(source, env);
        const ranges = sliceTokens(tokens);
        expect(ranges.length).toBeGreaterThan(1);

        const stageNames = ['renderer', 'lift', 'sanitize', 'innerHTML', 'postProcess'] as const;
        const times: Record<(typeof stageNames)[number], number[]> = {
            renderer: [],
            lift: [],
            sanitize: [],
            innerHTML: [],
            postProcess: [],
        };

        for (const [a, b] of ranges.slice(0, 12)) {
            for (let rep = 0; rep < 3; rep++) {
                let t0 = performance.now();
                const raw = md.renderer.render(tokens.slice(a, b), md.options, env);
                times.renderer.push(performance.now() - t0);

                t0 = performance.now();
                const lifted = liftTaskCheckedState(raw);
                times.lift.push(performance.now() - t0);

                t0 = performance.now();
                const clean = sanitize(lifted);
                times.sanitize.push(performance.now() - t0);

                const section = document.createElement('section');
                t0 = performance.now();
                section.innerHTML = clean;
                times.innerHTML.push(performance.now() - t0);

                t0 = performance.now();
                postProcessSection(section);
                times.postProcess.push(performance.now() - t0);
            }
        }

        const row = Object.fromEntries(
            stageNames.map((name) => [name, Number(median(times[name]).toFixed(2))]),
        );
        appendFileSync(
            RESULTS_PATH,
            JSON.stringify({ rangesMeasured: 12, reps: 3, mediansMs: row }) + '\n',
        );
        expect(Object.keys(row).length).toBe(stageNames.length);
    });
});
